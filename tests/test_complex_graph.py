from typing import TypedDict, Optional


# ── State ──────────────────────────────────────────────────
class TicketState(TypedDict):
    message: str
    intent: Optional[str]                # "billing" | "technical" | "general"
    sentiment: Optional[str]             # "positive" | "neutral" | "frustrated"
    escalation_level: int                # 0 = no escalation, 1 = senior, 2 = manager
    knowledge_base_hit: Optional[bool]
    resolution: Optional[str]
    customer_satisfied: Optional[bool]
    clarification_count: int             # how many times we've asked for clarification


# ── Node Functions ─────────────────────────────────────────
def classify_intent_and_sentiment(state: TicketState) -> TicketState:
    """Analyze the customer message for intent and sentiment."""
    msg = state["message"].lower()
    
    # Simple keyword-based classification
    if any(w in msg for w in ["bill", "charge", "payment", "refund"]):
        intent = "billing"
    elif any(w in msg for w in ["error", "crash", "bug", "install", "login"]):
        intent = "technical"
    else:
        intent = "general"
    
    if any(w in msg for w in ["angry", "furious", "unacceptable", "terrible"]):
        sentiment = "frustrated"
    elif any(w in msg for w in ["thanks", "great", "help"]):
        sentiment = "positive"
    else:
        sentiment = "neutral"
    
    return {
        **state,
        "intent": intent,
        "sentiment": sentiment,
    }


def handle_billing(state: TicketState) -> TicketState:
    """Look up billing information."""
    return {
        **state,
        "resolution": "Billing issue identified. Applied credit adjustment.",
        "knowledge_base_hit": True,
    }


def handle_technical(state: TicketState) -> TicketState:
    """Run technical diagnostics."""
    return {
        **state,
        "resolution": "Technical issue diagnosed. Steps sent to customer.",
        "knowledge_base_hit": True,
    }


def handle_general(state: TicketState) -> TicketState:
    """Provide general information."""
    return {
        **state,
        "resolution": "General inquiry answered with FAQ reference.",
        "knowledge_base_hit": True,
    }


def escalate_ticket(state: TicketState) -> TicketState:
    """Escalate to the next level of support."""
    return {
        **state,
        "escalation_level": state["escalation_level"] + 1,
        "resolution": f"Escalated to level {state['escalation_level'] + 1} support.",
    }


def ask_clarification(state: TicketState) -> TicketState:
    """Request more details from the customer."""
    return {
        **state,
        "clarification_count": state["clarification_count"] + 1,
        "resolution": None,  # Not resolved yet
    }


def check_satisfaction(state: TicketState) -> TicketState:
    """Check if the customer is satisfied (simulated)."""
    # In a real system this would wait for customer feedback
    return {
        **state,
        "customer_satisfied": state["sentiment"] != "frustrated",
    }


def close_ticket(state: TicketState) -> TicketState:
    """Finalize the support interaction."""
    return {**state, "resolution": f"[CLOSED] {state['resolution']}"}


# ── Condition Functions ────────────────────────────────────
def route_by_intent(state: TicketState) -> str:
    """Route to the appropriate handler based on detected intent."""
    intent_map = {
        "billing": "handle_billing",
        "technical": "handle_technical",
        "general": "handle_general",
    }

    intent = [state["intent"]]

    assert isinstance(intent, str)
    return intent_map[intent]


def check_escalation_needed(state: TicketState) -> str:
    """
    Decide if escalation is needed.
    Frustrated sentiment + no KB hit → escalate.
    Already escalated twice → close as unresolved.
    """
    if state["escalation_level"] >= 2:
        return "close_ticket"
    if state["sentiment"] == "frustrated" and not state["knowledge_base_hit"]:
        return "escalate_ticket"
    return "check_satisfaction"


def resolve_or_loop(state: TicketState) -> str:
    """After satisfaction check, close or loop back for clarification."""
    if state["customer_satisfied"]:
        return "close_ticket"
    elif state["clarification_count"] < 2:
        return "ask_clarification"
    else:
        return "escalate_ticket"