"""Hybrid Policy RAG (Okapi BM25 + dense vector embeddings fused with Reciprocal Rank Fusion)."""

from __future__ import annotations

import hashlib
import importlib
import math
import os
import re
from collections import Counter
from pathlib import Path
from typing import Protocol

from pydantic import BaseModel

POLICY_PATH = Path(__file__).resolve().parents[1] / "policies" / "reg_e_policy.md"

_STOP_WORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "has",
        "have",
        "in",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "was",
        "were",
        "will",
        "with",
    }
)
_TOKEN_RE = re.compile(r"[a-z0-9]+(?:[.\-][a-z0-9]+)*")
_HEADER_RE = re.compile(r"## \[([A-Z0-9-]+)\]\s*(?:\(([^)]+)\)\s*)?(.+)")


class PolicyChunk(BaseModel):
    section_id: str
    cfr_citation: str
    title: str
    body: str
    bm25_score: float = 0.0
    vector_score: float = 0.0
    rrf_score: float = 0.0


class EmbeddingProvider(Protocol):
    """Pluggable dense embedding backend for hybrid retrieval."""

    @property
    def backend_name(self) -> str: ...

    def embed_texts(self, texts: list[str]) -> list[list[float]]: ...


def _tokenize(text: str) -> list[str]:
    return [tok for tok in _TOKEN_RE.findall(text.lower()) if tok not in _STOP_WORDS]


def _l2_normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0.0:
        return vec
    return [v / norm for v in vec]


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


class CharNgramDenseProvider:
    """
    Deterministic zero-network dense embedder projecting word tokens and character 3..5-grams
    into a 384-dimensional L2-normalized vector via signed blake2b feature hashing.
    """

    def __init__(self, dim: int = 384) -> None:
        self._dim = dim

    @property
    def backend_name(self) -> str:
        return f"char_ngram_hash_{self._dim}d"

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            vec = [0.0] * self._dim
            tokens = _tokenize(text)
            for tok in tokens:
                self._accumulate(vec, f"w:{tok}", 2.0)
                padded = f"<{tok}>"
                for n in (3, 4, 5):
                    if len(padded) >= n:
                        for i in range(len(padded) - n + 1):
                            self._accumulate(vec, f"c:{padded[i : i + n]}", 0.65)
            vectors.append(_l2_normalize(vec))
        return vectors

    def _accumulate(self, vec: list[float], feature: str, weight: float) -> None:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        h = int.from_bytes(digest, "little")
        bucket = h % self._dim
        sign = 1.0 if ((h >> 63) & 1) == 0 else -1.0
        vec[bucket] += sign * weight


class FastEmbedProvider:
    """Optional ONNX local dense embedder backed by fastembed (zero external API egress)."""

    def __init__(self, model_name: str = "BAAI/bge-small-en-v1.5") -> None:
        self._model_name = model_name
        fastembed_mod = importlib.import_module("fastembed")
        self._model = fastembed_mod.TextEmbedding(model_name=model_name)

    @property
    def backend_name(self) -> str:
        return f"fastembed:{self._model_name}"

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [list(map(float, emb)) for emb in self._model.embed(texts)]


def build_default_embedding_provider() -> EmbeddingProvider:
    """Uses FastEmbed when SENTINEL_EMBEDDER=fastembed and installed; else deterministic offline hashing."""
    requested = os.getenv("SENTINEL_EMBEDDER", "").strip().lower()
    if requested == "fastembed":
        try:
            return FastEmbedProvider()
        except ImportError:
            pass
    return CharNgramDenseProvider()


class _BM25Index:
    """Pure-Python Okapi BM25 scorer."""

    def __init__(self, tokenized_docs: list[list[str]], k1: float = 1.5, b: float = 0.75) -> None:
        self._docs = tokenized_docs
        self._k1 = k1
        self._b = b
        self._n = len(tokenized_docs)
        self._doc_lens = [len(d) for d in tokenized_docs]
        self._avgdl = (sum(self._doc_lens) / self._n) if self._n > 0 else 1.0
        self._tfs = [Counter(d) for d in tokenized_docs]
        df: Counter[str] = Counter()
        for tf in self._tfs:
            for term in tf:
                df[term] += 1
        self._idf: dict[str, float] = {
            term: math.log(((self._n - freq + 0.5) / (freq + 0.5)) + 1.0)
            for term, freq in df.items()
        }

    def score_all(self, query_tokens: list[str]) -> list[float]:
        scores = [0.0] * self._n
        for term in query_tokens:
            idf = self._idf.get(term)
            if idf is None:
                continue
            for idx, tf_map in enumerate(self._tfs):
                tf = tf_map.get(term, 0)
                if tf == 0:
                    continue
                dl = self._doc_lens[idx]
                denom = tf + self._k1 * (1.0 - self._b + self._b * (dl / self._avgdl))
                scores[idx] += idf * ((tf * (self._k1 + 1.0)) / denom)
        return scores


class HybridPolicyRetriever:
    """Fuses Okapi BM25 lexical ranking with dense cosine similarity via Reciprocal Rank Fusion."""

    def __init__(
        self,
        policy_path: Path = POLICY_PATH,
        embedder: EmbeddingProvider | None = None,
        rrf_k: int = 60,
    ) -> None:
        self.policy_path = policy_path
        self.rrf_k = rrf_k
        self.embedder: EmbeddingProvider = embedder or build_default_embedding_provider()
        self.sections: list[PolicyChunk] = self._parse_sections(
            policy_path.read_text(encoding="utf-8")
        )
        tokenized_docs = [
            _tokenize(f"{s.section_id} {s.cfr_citation} {s.title} {s.body}") for s in self.sections
        ]
        self._bm25 = _BM25Index(tokenized_docs)
        doc_texts = [f"{s.title}. {s.cfr_citation}. {s.body}" for s in self.sections]
        self._doc_vectors = self.embedder.embed_texts(doc_texts) if doc_texts else []

    @property
    def dense_backend(self) -> str:
        return self.embedder.backend_name

    @property
    def valid_section_ids(self) -> set[str]:
        return {s.section_id for s in self.sections}

    @staticmethod
    def _parse_sections(markdown_text: str) -> list[PolicyChunk]:
        parts = re.split(r"\n(?=## \[)", markdown_text)
        sections: list[PolicyChunk] = []
        for part in parts:
            match = _HEADER_RE.search(part)
            if not match:
                continue
            sections.append(
                PolicyChunk(
                    section_id=match.group(1).strip(),
                    cfr_citation=(match.group(2) or "Internal Policy").strip(),
                    title=match.group(3).strip(),
                    body=part.strip(),
                )
            )
        return sections

    def retrieve(self, query: str, top_k: int = 4) -> list[PolicyChunk]:
        if not self.sections or top_k <= 0:
            return []

        bm25_scores = self._bm25.score_all(_tokenize(query))
        query_vec = self.embedder.embed_texts([query])[0]
        vec_scores = [_cosine_similarity(query_vec, doc_vec) for doc_vec in self._doc_vectors]

        bm25_ranked = sorted(range(len(self.sections)), key=lambda i: bm25_scores[i], reverse=True)
        vec_ranked = sorted(range(len(self.sections)), key=lambda i: vec_scores[i], reverse=True)

        bm25_pos = {doc_idx: rank for rank, doc_idx in enumerate(bm25_ranked, start=1)}
        vec_pos = {doc_idx: rank for rank, doc_idx in enumerate(vec_ranked, start=1)}

        fused: list[PolicyChunk] = []
        for idx, chunk in enumerate(self.sections):
            rrf = (1.0 / (self.rrf_k + bm25_pos[idx])) + (1.0 / (self.rrf_k + vec_pos[idx]))
            fused.append(
                chunk.model_copy(
                    update={
                        "bm25_score": round(bm25_scores[idx], 4),
                        "vector_score": round(vec_scores[idx], 4),
                        "rrf_score": round(rrf, 6),
                    }
                )
            )

        fused.sort(key=lambda c: (c.rrf_score, c.bm25_score, c.vector_score), reverse=True)
        return fused[:top_k]
