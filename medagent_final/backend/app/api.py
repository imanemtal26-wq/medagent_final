"""
FastAPI API layer for MedAgent AI.
Routes:
  POST /sessions/start
  POST /consultation/start
  POST /consultation/resume
  POST /consultation/answer
  POST /consultation/physician-review
  GET  /consultation/{thread_id}
  GET  /consultation/{thread_id}/report
  GET  /health
"""
import uuid
import logging
from fastapi import APIRouter, HTTPException
from langchain_core.messages import HumanMessage

from app.graph import medagent_graph
from app.models import (
    StartConsultationRequest,
    AnswerRequest,
    PhysicianReviewRequest,
    SessionStartRequest,
    ConsultationResponse,
)

router = APIRouter()
logger = logging.getLogger(__name__)


def _get_state(thread_id: str) -> dict:
    """Retrieve current graph state for a thread."""
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = medagent_graph.get_state(config)
    return snapshot.values if snapshot else {}


def _run_graph(thread_id: str, state_update: dict) -> dict:
    """Run the graph with a state update and return new state."""
    config = {"configurable": {"thread_id": thread_id}}
    result = medagent_graph.invoke(state_update, config)
    return result


@router.get("/health")
async def health_check():
    return {"status": "ok", "service": "MedAgent AI"}


@router.post("/sessions/start")
async def start_session(request: SessionStartRequest):
    """Create a new session thread."""
    thread_id = str(uuid.uuid4())
    return {"thread_id": thread_id, "status": "created"}


@router.post("/consultation/start")
async def start_consultation(request: StartConsultationRequest):
    """Start a consultation with an initial patient case."""
    thread_id = str(uuid.uuid4())

    initial_state = {
        "thread_id": thread_id,
        "patient_case": request.patient_case,
        "patient_answers": [],
        "question_count": 0,
        "messages": [HumanMessage(content=request.patient_case)],
        "awaiting_patient": False,
        "awaiting_physician": False,
    }

    try:
        result = _run_graph(thread_id, initial_state)
        return ConsultationResponse(
            thread_id=thread_id,
            status="question",
            current_question=result.get("current_question"),
            question_count=result.get("question_count", 0),
            awaiting_patient=result.get("awaiting_patient", False),
            message=f"Consultation démarrée. Question 1/5.",
        )
    except Exception as e:
        logger.error(f"Error starting consultation: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/consultation/answer")
async def submit_answer(request: AnswerRequest):
    """Submit a patient answer and advance the workflow."""
    state = _get_state(request.thread_id)
    if not state:
        raise HTTPException(status_code=404, detail="Session non trouvée.")

    if not state.get("awaiting_patient"):
        raise HTTPException(status_code=400, detail="Le système n'attend pas de réponse patient.")

    question_count = state.get("question_count", 0)
    current_question = state.get("current_question", "")
    patient_answers = list(state.get("patient_answers", []))

    # Record the answer
    patient_answers.append({
        "question": current_question,
        "answer": request.answer,
        "index": question_count,
    })

    update = {
        **state,
        "patient_answers": patient_answers,
        "question_count": question_count + 1,
        "awaiting_patient": False,
        "messages": state.get("messages", []) + [HumanMessage(content=request.answer)],
    }

    try:
        result = _run_graph(request.thread_id, update)
        new_question_count = result.get("question_count", 0)

        if result.get("final_report"):
            return ConsultationResponse(
                thread_id=request.thread_id,
                status="complete",
                final_report=result.get("final_report"),
            )

        if result.get("awaiting_physician"):
            return ConsultationResponse(
                thread_id=request.thread_id,
                status="physician_review",
                diagnostic_summary=result.get("diagnostic_summary"),
                interim_care=result.get("interim_care"),
                red_flags=result.get("red_flags", []),
                orientation_level=result.get("orientation_level"),
                awaiting_physician=True,
                message="Synthèse clinique générée. En attente de l'avis médecin.",
            )

        if result.get("awaiting_patient"):
            return ConsultationResponse(
                thread_id=request.thread_id,
                status="question",
                current_question=result.get("current_question"),
                question_count=new_question_count,
                awaiting_patient=True,
                message=f"Question {new_question_count + 1}/5",
            )

        return ConsultationResponse(
            thread_id=request.thread_id,
            status="processing",
            question_count=new_question_count,
        )

    except Exception as e:
        logger.error(f"Error processing answer: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/consultation/physician-review")
async def submit_physician_review(request: PhysicianReviewRequest):
    """Submit physician's assessment and generate final report."""
    state = _get_state(request.thread_id)
    if not state:
        raise HTTPException(status_code=404, detail="Session non trouvée.")

    update = {
        **state,
        "physician_treatment": request.physician_treatment,
        "awaiting_physician": False,
    }

    try:
        result = _run_graph(request.thread_id, update)
        return ConsultationResponse(
            thread_id=request.thread_id,
            status="complete",
            final_report=result.get("final_report"),
            message="Rapport final généré.",
        )
    except Exception as e:
        logger.error(f"Error in physician review: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/consultation/resume")
async def resume_consultation(request: AnswerRequest):
    """Resume a paused consultation (alias for answer endpoint)."""
    return await submit_answer(request)


@router.get("/consultation/{thread_id}")
async def get_consultation_state(thread_id: str):
    """Get current state of a consultation."""
    state = _get_state(thread_id)
    if not state:
        raise HTTPException(status_code=404, detail="Session non trouvée.")

    status = "processing"
    if state.get("final_report"):
        status = "complete"
    elif state.get("awaiting_physician"):
        status = "physician_review"
    elif state.get("awaiting_patient"):
        status = "question"

    return ConsultationResponse(
        thread_id=thread_id,
        status=status,
        current_question=state.get("current_question"),
        question_count=state.get("question_count", 0),
        awaiting_patient=state.get("awaiting_patient", False),
        awaiting_physician=state.get("awaiting_physician", False),
        diagnostic_summary=state.get("diagnostic_summary"),
        interim_care=state.get("interim_care"),
        red_flags=state.get("red_flags", []),
        orientation_level=state.get("orientation_level"),
        physician_treatment=state.get("physician_treatment"),
        final_report=state.get("final_report"),
    )


@router.get("/consultation/{thread_id}/report")
async def get_report(thread_id: str):
    """Get the final report for a consultation."""
    state = _get_state(thread_id)
    if not state:
        raise HTTPException(status_code=404, detail="Session non trouvée.")
    if not state.get("final_report"):
        raise HTTPException(status_code=404, detail="Rapport non encore disponible.")

    return {
        "thread_id": thread_id,
        "final_report": state.get("final_report"),
        "orientation_level": state.get("orientation_level"),
        "red_flags": state.get("red_flags", []),
    }
