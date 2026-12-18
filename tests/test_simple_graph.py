import asyncio

import pytest

from document_review import build_graph


def run_graph(content: str) -> dict:
    """Compile the graph and run one document through it (sync wrapper)."""
    return asyncio.run(build_graph().run({"content": content}))


# ── Routing by quality score ───────────────────────────────
@pytest.mark.parametrize(
    "content, score, approved, reason",
    [
        # score >= 1.0 gets capped to 1.0 -> approve
        ("A" * 150, 1.0, True, "Quality check passed"),
        # exactly 0.80 -> approve (>= 0.8 boundary)
        ("A" * 80, 0.8, True, "Quality check passed"),
        # 0.79 -> revise (falls below 0.8)
        ("A" * 79, 0.79, False, "Needs minor revisions"),
        # exactly 0.40 -> revise (>= 0.4 boundary)
        ("A" * 40, 0.40, False, "Needs minor revisions"),
        # 0.39 -> reject
        ("A" * 39, 0.39, False, "Does not meet minimum quality bar"),
        # empty content -> 0.0 -> reject
        ("", 0.0, False, "Does not meet minimum quality bar"),
    ],
)
def test_route_by_quality(content, score, approved, reason):
    result = run_graph(content)

    print("First result:", result)

    # Classifier ran
    assert result["score"] == score
    assert result["content"] == content   # original key preserved through merges

    # Exactly one terminal ran, with the right verdict
    assert result["approved"] is approved
    assert result["reason"] == reason


# ── Structural properties ──────────────────────────────────
def test_all_three_outcomes_are_reachable():
    outcomes = {run_graph(text)["reason"] for text in ["A" * 90, "A" * 50, "A" * 5]}

    print("Second result:", outcomes)
    assert outcomes == {
        "Quality check passed",
        "Needs minor revisions",
        "Does not meet minimum quality bar",
    }


def test_start_node_sets_score_before_routing():
    result = run_graph("A" * 90)

    print("third result:", result)
    assert "score" in result                # set by classify_document
    assert result["score"] == 0.9