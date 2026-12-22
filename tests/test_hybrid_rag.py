"""Tests for Hybrid Policy RAG (BM25 + dense vector RRF) over expanded 12 CFR Part 1005 corpus."""

from packs.banking.rag import HybridPolicyRetriever


def test_expanded_corpus_integrity() -> None:
    retriever = HybridPolicyRetriever()
    assert len(retriever.sections) >= 25
    ids = {s.section_id for s in retriever.sections}
    assert len(ids) == len(retriever.sections)
    # Preserve all legacy section IDs
    for legacy_id in (
        "REG-E-101",
        "REG-E-102",
        "REG-E-103",
        "REG-E-104",
        "REG-E-105",
        "CFPB-201",
        "CFPB-202",
    ):
        assert legacy_id in ids
    assert "REG-E-106" in ids
    assert all(s.cfr_citation for s in retriever.sections)


def test_bm25_exact_cfr_and_rrf_ordering() -> None:
    retriever = HybridPolicyRetriever()
    results = retriever.retrieve("12 CFR 1005.11 new account 20 business days 90 days", top_k=4)
    assert len(results) == 4
    # Scores are sorted descending by RRF
    assert all(results[i].rrf_score >= results[i + 1].rrf_score for i in range(len(results) - 1))
    top_ids = {c.section_id for c in results}
    assert "REG-E-116" in top_ids or "REG-E-102" in top_ids


def test_routine_inquiry_and_zelle_retrieval() -> None:
    retriever = HybridPolicyRetriever()
    inq = retriever.retrieve(
        "I ordered a card and want to know delivery tracking arrival time", top_k=4
    )
    assert "REG-E-106" in {c.section_id for c in inq}

    zelle = retriever.retrieve("unauthorized Zelle transfer from compromised phone app", top_k=4)
    assert "CFPB-204" in {c.section_id for c in zelle}
