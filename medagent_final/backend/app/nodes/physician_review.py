"""
Physician Review node — Human-in-the-Loop.
"""

import logging
from app.state import MedicalState

logger = logging.getLogger(__name__)


def physician_review_node(state: MedicalState) -> MedicalState:
    """Pause the workflow until the physician submits a treatment/recommendation."""

    if state.get("physician_treatment"):
        logger.info("[PhysicianReview] Physician input received.")
        return {
            **state,
            "awaiting_physician": False,
            "next": "report_agent",
        }

    logger.info("[PhysicianReview] Waiting for physician input.")
    return {
        **state,
        "awaiting_physician": True,
        "next": "FINISH",
    }
