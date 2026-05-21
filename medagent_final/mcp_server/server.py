"""
MCP Server — MedAgent AI
Port 8001
Tools : check_red_flags, get_medical_guidelines, get_specialist_recommendation
"""
import json
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler

logging.basicConfig(level=logging.INFO, format="%(asctime)s [MCP] %(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

RED_FLAG_PATTERNS = {
    "douleur thoracique":      ["douleur thoracique", "douleur poitrine", "poitrine"],
    "difficulté respiratoire": ["difficulté respiratoire", "essoufflement", "dyspnée", "respirer"],
    "sueurs froides":          ["sueurs froides", "sueur froide"],
    "confusion":               ["confusion", "confus", "désorienté"],
    "perte de connaissance":   ["perte de connaissance", "syncope", "évanoui"],
    "fièvre élevée":           ["39°", "40°", "41°", " 39 ", " 40 ", "forte fièvre"],
    "douleur intense":         ["douleur intense", "douleur insupportable", "très forte douleur"],
    "saignement":              ["sang", "saignement", "hémorragie"],
}


def tool_check_red_flags(args):
    text = args.get("text", "").lower()
    detected = [flag for flag, kws in RED_FLAG_PATTERNS.items() if any(kw in text for kw in kws)]
    level = "eleve" if detected else "faible"
    reco = (
        "Signes d'alerte détectés. Consultation urgente. Appeler le 15 si nécessaire."
        if detected else
        "Aucun signe critique. Surveillance recommandée."
    )
    logger.info(f"check_red_flags → {detected}, niveau={level}")
    return {"has_red_flags": bool(detected), "red_flags": detected, "orientation_level": level, "recommendation": reco}


def tool_get_medical_guidelines(args):
    condition = args.get("condition", "").lower()
    db = {
        "respiratoire": "Repos, hydratation, surveiller température. Consulter si fièvre > 38.5°C.",
        "cardiaque": "Repos immédiat. Douleur thoracique → appeler le 15.",
        "digestif": "Régime léger, hydratation. Surveiller déshydratation.",
    }
    for key, guideline in db.items():
        if key in condition:
            return {"guidelines": guideline}
    return {"guidelines": "Repos, hydratation 1,5-2L/jour, surveillance, consulter si aggravation dans 48h."}


def tool_get_specialist_recommendation(args):
    level = args.get("orientation_level", "faible")
    mapping = {
        "eleve":  {"specialist": "Urgences", "delay": "Immédiatement", "recommendation": "Aller aux urgences ou appeler le 15."},
        "modere": {"specialist": "Médecin généraliste", "delay": "24-48h", "recommendation": "Consultation dans les 24-48h."},
        "faible": {"specialist": "Médecin généraliste", "delay": "72h si aggravation", "recommendation": "Surveillance. Consulter si aggravation."},
    }
    return mapping.get(level, mapping["faible"])


TOOLS = {
    "check_red_flags": tool_check_red_flags,
    "get_medical_guidelines": tool_get_medical_guidelines,
    "get_specialist_recommendation": tool_get_specialist_recommendation,
}


class MCPHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args): logger.info(f"{self.address_string()} {fmt % args}")

    def do_GET(self):
        if self.path == "/health":
            self._respond(200, {"status": "ok", "tools": list(TOOLS.keys())})
        elif self.path == "/tools":
            self._respond(200, {"tools": [{"name": n} for n in TOOLS]})
        else:
            self._respond(404, {"error": "Not found"})

    def do_POST(self):
        if self.path == "/tools/call":
            try:
                length = int(self.headers.get("Content-Length", 0))
                payload = json.loads(self.rfile.read(length))
                name = payload.get("name")
                args = payload.get("arguments", {})
                if name not in TOOLS:
                    self._respond(400, {"error": f"Outil inconnu: {name}"})
                    return
                self._respond(200, TOOLS[name](args))
            except Exception as e:
                logger.error(f"Erreur: {e}")
                self._respond(500, {"error": str(e)})
        else:
            self._respond(404, {"error": "Not found"})

    def _respond(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    port = 8001
    server = HTTPServer(("0.0.0.0", port), MCPHandler)
    logger.info(f"🏥 MCP Server démarré → http://localhost:{port}")
    logger.info(f"   Tools : {', '.join(TOOLS.keys())}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Arrêt du serveur MCP.")
