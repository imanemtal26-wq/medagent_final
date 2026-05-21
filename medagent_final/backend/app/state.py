from typing import Annotated, Optional, List
from typing_extensions import TypedDict, Literal
from langgraph.graph.message import add_messages


class MedicalState(TypedDict, total=False):
    messages: Annotated[list, add_messages]
    next: Literal["diagnostic_agent", "physician_review", "report_agent", "FINISH"]
    thread_id: str
    patient_case: str
    patient_answers: List[dict]
    question_count: int
    current_question: str
    diagnostic_summary: str
    interim_care: str
    red_flags: List[str]
    orientation_level: Literal["faible", "modere", "eleve"]
    awaiting_patient: bool
    awaiting_physician: bool
    physician_treatment: str
    final_report: str
