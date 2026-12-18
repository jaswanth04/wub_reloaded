from typing import TypedDict, Optional, Callable, TypeVar, Any
from collections.abc import Awaitable, Mapping

from graph import StateGraph, CompiledStateGraph
from base_node import Node, StaticEdge, ConditionalEdge, END




# ── State ──────────────────────────────────────────────────
class DocState(TypedDict):
    content: str
    score: Optional[float]          # set by classifier
    reason: Optional[str]           # set by review node
    approved: Optional[bool]


# ── Node Functions (unchanged) ─────────────────────────────
async def classify_document(state: DocState) -> DocState:
    """Score the document on quality (simulated)."""
    content = state["content"]
    # Dummy scoring logic
    score = len(content) / 100.0 if content else 0.0
    return {**state, "score": min(score, 1.0)}


async def approve_document(state: DocState) -> DocState:
    return {**state, "approved": True, "reason": "Quality check passed"}


async def revise_document(state: DocState) -> DocState:
    return {**state, "approved": False, "reason": "Needs minor revisions"}


async def reject_document(state: DocState) -> DocState:
    return {**state, "approved": False, "reason": "Does not meet minimum quality bar"}


# ── Condition Function (unchanged) ─────────────────────────
def route_by_quality(state: DocState) -> str:
    """Returns the target node name based on quality score."""
    score = state.get("score", 0.0)
    assert score is not None
    if score >= 0.8:
        return "approve_document"
    elif score >= 0.4:
        return "revise_document"
    else:
        return "reject_document"


# ── Adapter: (state) -> (state, node) ──────────────────────
# Generic adapt — now State flows through instead of becoming dict[Unknown, Unknown]
S = TypeVar("S", bound=Mapping[str, Any])


def adapt(
    fn: Callable[[S], Awaitable[S]],
) -> Callable[[S, object], Awaitable[S]]:
    async def wrapped(state: S, node: object) -> S:
        return await fn(state)
    return wrapped

# ── Graph wiring ───────────────────────────────────────────
def build_graph() -> CompiledStateGraph[DocState]:
    g = StateGraph[DocState]("document_review")

    g.add_node(Node[DocState]("classify_document", adapt(classify_document), max_fanout_edges=3))
    g.add_node(Node[DocState]("approve_document",  adapt(approve_document),  max_fanout_edges=1))
    g.add_node(Node[DocState]("revise_document",   adapt(revise_document),   max_fanout_edges=1))
    g.add_node(Node[DocState]("reject_document",   adapt(reject_document),   max_fanout_edges=1))

    g.set_start_node("classify_document")

    g.add_edge(
        "classify_document",
        ConditionalEdge[DocState](
            name="route_by_quality",
            router=route_by_quality,
            routes={
                "approve_document": "approve_document",
                "revise_document":  "revise_document",
                "reject_document":  "reject_document",
            },
        ),
    )

    g.add_edge("approve_document", StaticEdge[DocState]("done", END))
    g.add_edge("revise_document",  StaticEdge[DocState]("done", END))
    g.add_edge("reject_document",  StaticEdge[DocState]("done", END))

    return g.compile()


if __name__ == "__main__":
    import asyncio

    compiled = build_graph()

    for text in ["A" * 90, "A" * 50, "A" * 10]:
        initial_state = {
            "content": "text"
        }
        result = asyncio.run(compiled.run(initial_state))
        print(f"{len(text):>3} chars -> score={result['score']:<4} "
              f"approved={result['approved']} reason={result['reason']!r}")