"""
MCP Client — appelle le serveur MCP, fallback local si indisponible.
"""
import httpx
import logging

logger = logging.getLogger(__name__)
MCP_SERVER_URL = "http://localhost:8001"


async def call_mcp_tool(tool_name: str, arguments: dict) -> dict:
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.post(
                f"{MCP_SERVER_URL}/tools/call",
                json={"name": tool_name, "arguments": arguments},
            )
            response.raise_for_status()
            return response.json()
    except Exception as e:
        logger.warning(f"MCP indisponible ({e}), fallback local pour '{tool_name}'")
        return _local_fallback(tool_name, arguments)


def _local_fallback(tool_name: str, arguments: dict) -> dict:
    if tool_name == "check_red_flags":
        return _check_red_flags_local(arguments.get("text", ""))
    elif tool_name == "get_medical_guidelines":
        return {"guidelines": "Repos, hydratation, surveillance. Consulter si aggravation."}
    elif tool_name == "get_specialist_recommendation":
        level = arguments.get("orientation_level", "faible")
        mapping = {
            "eleve": "Orientation urgences recommandée.",
            "modere": "Consultation dans les 24-48h.",
            "faible": "Surveillance à domicile.",
        }
        return {"recommendation": mapping.get(level, mapping["faible"])}
    return {"error": f"Outil inconnu: {tool_name}"}


def _check_red_flags_local(text: str) -> dict:
    text_lower = text.lower()
    patterns = {
        "douleur thoracique": ["douleur thoracique", "douleur poitrine", "poitrine"],
        "difficulté respiratoire": ["difficulté respiratoire", "essoufflement", "dyspnée", "respirer"],
        "sueurs froides": ["sueurs froides", "sueur froide"],
        "confusion": ["confusion", "confus", "désorienté"],
        "perte de connaissance": ["perte de connaissance", "syncope", "évanoui"],
        "fièvre élevée": ["39°", "40°", "41°", " 39 ", " 40 ", " 41 ", "forte fièvre"],
        "douleur intense": ["douleur intense", "douleur insupportable", "très forte douleur"],
        "saignement": ["sang", "saignement", "hémorragie"],
    }
    detected = [flag for flag, kws in patterns.items() if any(kw in text_lower for kw in kws)]
    level = "eleve" if detected else "faible"
    reco = (
        "Signes d'alerte détectés. Consultation médicale urgente. Appeler le 15 si aggravation."
        if detected else
        "Aucun signe critique. Surveillance recommandée."
    )
    return {"has_red_flags": bool(detected), "red_flags": detected, "orientation_level": level, "recommendation": reco}
