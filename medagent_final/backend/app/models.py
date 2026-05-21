from pydantic import BaseModel
from typing import Optional, List


class StartConsultationRequest(BaseModel):
    patient_case: str


class AnswerRequest(BaseModel):
    thread_id: str
    answer: str


class PhysicianReviewRequest(BaseModel):
    thread_id: str
    physician_treatment: str


class SessionStartRequest(BaseModel):
    patient_case: Optional[str] = None


class ConsultationResponse(BaseModel):
    thread_id: str
    status: str
    message: Optional[str] = None
    current_question: Optional[str] = None
    question_count: Optional[int] = None
    awaiting_patient: Optional[bool] = None
    awaiting_physician: Optional[bool] = None
    diagnostic_summary: Optional[str] = None
    interim_care: Optional[str] = None
    red_flags: Optional[List[str]] = None
    orientation_level: Optional[str] = None
    physician_treatment: Optional[str] = None
    final_report: Optional[str] = None
