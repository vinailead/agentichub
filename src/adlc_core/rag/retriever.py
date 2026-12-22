"""Shared Hybrid Policy RAG: Okapi BM25 + deterministic dense feature-hashing + RRF (k=60)."""

from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path
from typing import Any

_TOKEN_RE = re.compile(r"[a-z0-9]{2,}")


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def _dense_vector(text: str, dims: int = 384) -> list[float]:
    """Deterministic signed feature-hashing embedding over words and char 3..5-grams."""
    vec = [0.0] * dims
    lower = text.lower()
    features = list(_tokenize(lower))
    for n in (3, 4, 5):
        if len(lower) >= n:
            features.extend(lower[i : i + n] for i in range(min(len(lower) - n + 1, 240)))
    for feat in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "little") % dims
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


class HybridPolicyRetriever:
    """Reusable BM25 + dense cosine RRF (k=60) retriever over markdown policy corpora."""

    def __init__(
        self,
        policy_path: Path,
        section_prefix: str,
        *,
        k1: float = 1.5,
        b: float = 0.75,
        rrf_k: int = 60,
    ) -> None:
        self.policy_path = policy_path
        self.section_prefix = section_prefix
        self.k1 = k1
        self.b = b
        self.rrf_k = rrf_k
        self._chunks = self._load_chunks()
        self._doc_tokens = [_tokenize(f"{c['title']} {c['body']}") for c in self._chunks]
        self._doc_vecs = [_dense_vector(f"{c['title']} {c['body']}") for c in self._chunks]
        self._avgdl = (
            sum(len(t) for t in self._doc_tokens) / len(self._doc_tokens)
            if self._doc_tokens
            else 1.0
        )
        self._df: dict[str, int] = {}
        for toks in self._doc_tokens:
            for term in set(toks):
                self._df[term] = self._df.get(term, 0) + 1

    def _load_chunks(self) -> list[dict[str, str]]:
        text = self.policy_path.read_text(encoding="utf-8")
        pattern = re.compile(
            rf"^## \[(?P<id>{re.escape(self.section_prefix)}-[A-Z]+-\d+)\]\s+(?P<title>.+)$",
            re.MULTILINE,
        )
        matches = list(pattern.finditer(text))
        return [
            {
                "section_id": m.group("id"),
                "title": m.group("title").strip(),
                "body": text[
                    m.end() : matches[i + 1].start() if i + 1 < len(matches) else len(text)
                ].strip(),
            }
            for i, m in enumerate(matches)
        ]

    @property
    def valid_section_ids(self) -> set[str]:
        return {c["section_id"] for c in self._chunks}

    def _bm25_scores(self, query_tokens: list[str]) -> list[float]:
        n_docs = len(self._doc_tokens)
        scores: list[float] = []
        for toks in self._doc_tokens:
            dl = len(toks)
            tf_map: dict[str, int] = {}
            for t in toks:
                tf_map[t] = tf_map.get(t, 0) + 1
            score = 0.0
            for q in query_tokens:
                tf = tf_map.get(q, 0)
                if tf == 0:
                    continue
                df = self._df.get(q, 0)
                idf = math.log(((n_docs - df + 0.5) / (df + 0.5)) + 1.0)
                denom = tf + self.k1 * (1.0 - self.b + self.b * (dl / self._avgdl))
                score += idf * ((tf * (self.k1 + 1.0)) / denom)
            scores.append(score)
        return scores

    def retrieve(self, query: str, top_k: int = 4) -> list[dict[str, Any]]:
        if not self._chunks:
            return []
        q_tokens = _tokenize(query)
        q_vec = _dense_vector(query)

        bm25 = self._bm25_scores(q_tokens)
        dense = [_cosine(q_vec, dv) for dv in self._doc_vecs]

        bm25_rank = {
            idx: rank
            for rank, idx in enumerate(
                sorted(range(len(bm25)), key=lambda i: (-bm25[i], self._chunks[i]["section_id"])),
                start=1,
            )
        }
        dense_rank = {
            idx: rank
            for rank, idx in enumerate(
                sorted(range(len(dense)), key=lambda i: (-dense[i], self._chunks[i]["section_id"])),
                start=1,
            )
        }

        fused: list[tuple[float, int]] = []
        for idx in range(len(self._chunks)):
            rrf_score = (1.0 / (self.rrf_k + bm25_rank[idx])) + (
                1.0 / (self.rrf_k + dense_rank[idx])
            )
            fused.append((rrf_score, idx))
        fused.sort(key=lambda item: (-item[0], self._chunks[item[1]]["section_id"]))
        return [
            {**self._chunks[idx], "score": round(score, 6)}
            for score, idx in fused[:top_k]
        ]
