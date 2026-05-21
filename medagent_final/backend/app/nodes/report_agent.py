"""
Report Agent — generates the final structured clinical report.
"""

import logging
from datetime import datetime
from app.state import MedicalState

logger = logging.getLogger(__name__)

ETHICAL_DISCLAIMER = "⚠️ Ce système ne remplace pas une consultation médicale."


def report_agent_node(state: MedicalState) -> MedicalState:
    """Generate the final report after physician review."""

    logger.info("[ReportAgent] Generating final report.")
    now = datetime.now().strftime("%d/%m/%Y à %H:%M")

    patient_answers = state.get("patient_answers", [])
    red_flags = state.get("red_flags", [])

    qa_section = ""
    for i, qa in enumerate(patient_answers):
        qa_section += f"  Q{i + 1}: {qa.get('question', '')}\n"
        qa_section += f"  R{i + 1}: {qa.get('answer', 'Non renseigné')}\n\n"

    empty_qa = "  Aucune réponse enregistrée.\n"

    if red_flags:
        rf_section = "  ⚠️ Signes d'alerte détectés :\n"
        for rf in red_flags:
            rf_section += f"    • {rf}\n"
    else:
        rf_section = "  ✅ Aucun signe d'alerte critique détecté.\n"

    orientation_map = {
        "faible": "🟢 FAIBLE",
        "modere": "🟡 MODÉRÉ",
        "eleve": "🔴 ÉLEVÉ",
    }
    orientation_display = orientation_map.get(
        state.get("orientation_level", "faible"),
        "🟡 MODÉRÉ",
    )

    qa_to_display = qa_section if qa_section else empty_qa

    report = f"""
╔══════════════════════════════════════════════════════════════════╗
║           RAPPORT CLINIQUE PRÉLIMINAIRE — MedAgent AI           ║
╚══════════════════════════════════════════════════════════════════╝

📅 Date : {now}
🔖 Session : {state.get('thread_id', 'N/A')}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. CAS INITIAL DU PATIENT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{state.get('patient_case', 'Non renseigné')}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
2. QUESTIONNAIRE PATIENT (5 QUESTIONS)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{qa_to_display}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
3. SIGNES D'ALERTE (RED FLAGS — via MCP)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{rf_section}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
4. NIVEAU D'ORIENTATION CLINIQUE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  {orientation_display}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
5. SYNTHÈSE CLINIQUE PRÉLIMINAIRE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{state.get('diagnostic_summary', 'Non générée.')}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
6. RECOMMANDATION INTERMÉDIAIRE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{state.get('interim_care', 'Non générée.')}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
7. AVIS DU MÉDECIN TRAITANT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{state.get('physician_treatment', 'Aucun avis renseigné.')}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚠️  AVERTISSEMENT ÉTHIQUE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{ETHICAL_DISCLAIMER}
Ce rapport est généré à titre académique uniquement.
Il ne constitue pas un acte médical ni un diagnostic définitif.
Consultez toujours un professionnel de santé qualifié.

╔══════════════════════════════════════════════════════════════════╗
║                    FIN DU RAPPORT — MedAgent AI                 ║
╚══════════════════════════════════════════════════════════════════╝
""".strip()

    logger.info("[ReportAgent] Final report generated.")

    return {
        **state,
        "final_report": report,
        "awaiting_physician": False,
        "awaiting_patient": False,
        "next": "FINISH",
    }
