"""
Supervisor node — routes the workflow according to the shared state.
"""

import logging
from app.state import MedicalState

logger = logging.getLogger(__name__)


def supervisor_node(state: MedicalState) -> MedicalState:
    """Decide the next agent without creating infinite loops."""

    logger.info(
        "[Supervisor] q=%s awaiting_patient=%s awaiting_physician=%s treatment=%s report=%s",
        state.get("question_count", 0),
        state.get("awaiting_patient", False),
        state.get("awaiting_physician", False),
        bool(state.get("physician_treatment")),
        bool(state.get("final_report")),
    )

    if state.get("final_report"):
        return {**state, "next": "FINISH"}

    if state.get("physician_treatment"):
        return {**state, "next": "report_agent"}

    if state.get("awaiting_physician"):
        return {**state, "next": "physician_review"}

    return {**state, "next": "diagnostic_agent"}


def supervisor_router(state: MedicalState) -> str:
    """Return the next node name for LangGraph conditional routing."""

    return state.get("next", "diagnostic_agent")
