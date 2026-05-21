"""
Diagnostic Agent — asks 5 patient questions, calls MCP/fallback red-flag tool,
and produces a preliminary clinical synthesis.
"""

import asyncio
import logging

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage

from app.state import MedicalState
from app.tools.patient_tools import get_next_question
from app.tools.care_tools import recommend_interim_care
from app.tools.mcp_client import call_mcp_tool

logger = logging.getLogger(__name__)


def diagnostic_agent_node(state: MedicalState) -> MedicalState:
    """Run the diagnostic step once, then stop for API/human interaction."""

    question_count = state.get("question_count", 0)
    patient_answers = state.get("patient_answers", [])
    patient_case = state.get("patient_case", "")

    # If the API has not yet received the answer, stop cleanly.
    if state.get("awaiting_patient", False):
        logger.info("[DiagnosticAgent] Waiting for patient answer.")
        return {
            **state,
            "next": "FINISH",
        }

    # Ask exactly 5 successive questions.
    if question_count < 5:
        next_q = get_next_question(question_count)
        logger.info("[DiagnosticAgent] Question %s/5: %s", question_count + 1, next_q)
        return {
            **state,
            "current_question": next_q,
            "awaiting_patient": True,
            "awaiting_physician": False,
            "next": "FINISH",
            "messages": state.get("messages", []) + [AIMessage(content=next_q)],
        }

    # After 5 answers: red flags + summary + interim care.
    logger.info("[DiagnosticAgent] 5 answers received. Starting analysis.")

    qa_text = f"Cas initial : {patient_case}\n\n"
    for i, qa in enumerate(patient_answers):
        qa_text += (
            f"Q{i + 1}: {qa.get('question', '')}\n"
            f"R{i + 1}: {qa.get('answer', '')}\n\n"
        )

    mcp_result = _run_async(call_mcp_tool("check_red_flags", {"text": qa_text}))
    red_flags = mcp_result.get("red_flags", [])
    orientation_level = mcp_result.get("orientation_level", "faible")

    diagnostic_summary = _generate_summary(
        patient_case=patient_case,
        patient_answers=patient_answers,
        orientation_level=orientation_level,
    )

    interim_care = recommend_interim_care(orientation_level, red_flags)

    logger.info(
        "[DiagnosticAgent] Analysis complete. orientation=%s red_flags=%s",
        orientation_level,
        red_flags,
    )

    return {
        **state,
        "red_flags": red_flags,
        "orientation_level": orientation_level,
        "diagnostic_summary": diagnostic_summary,
        "interim_care": interim_care,
        "awaiting_patient": False,
        "awaiting_physician": True,
        "next": "FINISH",
    }


def _run_async(coro):
    """Run an async MCP call safely from sync LangGraph node code."""

    try:
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            return asyncio.run(coro)

        if loop.is_running():
            import concurrent.futures

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(asyncio.run, coro)
                return future.result()

        return loop.run_until_complete(coro)

    except Exception as e:
        logger.error("Async/MCP error: %s", e)
        from app.tools.mcp_client import _check_red_flags_local

        return _check_red_flags_local("")


def _generate_summary(patient_case: str, patient_answers: list, orientation_level: str) -> str:
    """Generate a safe preliminary clinical summary. Uses OpenAI only if API key exists."""

    qa_text = "\n".join(
        [
            f"Q: {qa.get('question', '')}\nR: {qa.get('answer', '')}"
            for qa in patient_answers
        ]
    )

    try:
        llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0.3)
        prompt = f"""Tu es un assistant médical académique.
Rédige une synthèse clinique préliminaire COURTE (5-8 lignes).

RÈGLES STRICTES :
- Ne jamais émettre de diagnostic définitif
- Utiliser "orientation clinique préliminaire"
- Rester factuel et prudent
- Niveau d'orientation : {orientation_level}

Cas patient : {patient_case}

Questions/Réponses :
{qa_text}

Synthèse clinique préliminaire :"""

        response = llm.invoke([HumanMessage(content=prompt)])
        return response.content

    except Exception as e:
        logger.warning("LLM unavailable, using local summary fallback: %s", e)
        return (
            "Synthèse clinique préliminaire :\n"
            f"Le patient décrit le cas suivant : {patient_case}\n"
            f"Les réponses au questionnaire ont été intégrées à l'analyse.\n"
            f"Niveau d'orientation clinique préliminaire : {orientation_level}.\n"
            "Cette synthèse reste prudente et ne constitue pas un diagnostic définitif.\n"
            "Une validation par le médecin traitant est nécessaire.\n"
            "Ce système ne remplace pas une consultation médicale."
        )
