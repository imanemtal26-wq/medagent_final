# Rapport Technique — MedAgent AI

**Projet :** Système multi-agents médical avec LangGraph  
**Cadre :** Projet académique — Exercice d'orientation clinique préliminaire  
**Technologies :** LangGraph, LangChain, FastAPI, MCP, React/Vite, OpenAI  

---

## 1. Introduction

MedAgent AI est une application académique simulant un workflow d'orientation clinique préliminaire. Elle illustre l'utilisation de LangGraph pour orchestrer plusieurs agents intelligents, avec intégration d'un Human-in-the-Loop représentant le médecin traitant.

---

## 2. Objectif du projet

- Modéliser un workflow multi-agents structuré avec LangGraph
- Gérer un état partagé entre plusieurs agents via un `TypedDict`
- Intégrer des tools LangChain et un serveur MCP externe
- Implémenter le pattern Human-in-the-Loop
- Exposer l'ensemble via une API FastAPI
- Développer une interface React professionnelle

---

## 3. Architecture logicielle

```
Frontend React (Vite) ←→ FastAPI (port 8000) ←→ LangGraph Graph
                                               ↕
                                        MCP Server (port 8001)
                                               ↕
                                          OpenAI GPT-3.5
```

Chaque consultation est identifiée par un `thread_id` UUID. L'état est persisté en mémoire via `MemorySaver` de LangGraph.

---

## 4. Rôle de chaque agent

### Supervisor (`nodes/supervisor.py`)
- Reçoit le contrôle après chaque nœud
- Lit l'état partagé et décide du prochain nœud
- Conditions de routage :
  - `final_report` présent → FINISH
  - `awaiting_physician` et pas de traitement → physician_review
  - `physician_treatment` présent et pas de rapport → report_agent
  - `question_count >= 5` et `diagnostic_summary` → physician_review
  - Sinon → diagnostic_agent

### Diagnostic Agent (`nodes/diagnostic_agent.py`)
- Vérifie si `awaiting_patient = True` → s'arrête (attend réponse via API)
- Sinon, pose la question suivante via `patient_tools.get_next_question()`
- Après 5 réponses : appelle MCP `check_red_flags`, génère synthèse via LLM, génère recommandation

### Physician Review (`nodes/physician_review.py`)
- Si `physician_treatment` présent → met `awaiting_physician = False` et passe
- Sinon → maintient `awaiting_physician = True` (pause workflow)

### Report Agent (`nodes/report_agent.py`)
- Génère un rapport texte structuré avec toutes les informations
- Inclut obligatoirement : "Ce système ne remplace pas une consultation médicale."
- Met `next = FINISH`

---

## 5. Workflow LangGraph

```
START → supervisor → diagnostic_agent ← (boucle 5 questions via API)
                   ↓ (5 réponses collectées)
             supervisor → physician_review ← (pause Human-in-the-Loop)
                        ↓ (avis médecin soumis)
             supervisor → report_agent
                        ↓
             supervisor → END
```

Le graphe utilise `add_conditional_edges` sur le nœud `supervisor` pour router dynamiquement vers les 4 destinations possibles.

---

## 6. État partagé (`MedicalState`)

```python
class MedicalState(TypedDict, total=False):
    messages: Annotated[list, add_messages]  # Historique LangChain
    next: Literal[...]                       # Routing supervisor
    thread_id: str                           # Identifiant session
    patient_case: str                        # Cas initial
    patient_answers: List[dict]              # Q/R collectées
    question_count: int                      # 0..5
    current_question: str                    # Question en cours
    diagnostic_summary: str                  # Synthèse LLM
    interim_care: str                        # Recommandation prudente
    red_flags: List[str]                     # Signaux MCP
    orientation_level: str                   # faible/modere/eleve
    awaiting_patient: bool                   # Pause patient
    awaiting_physician: bool                 # Pause médecin
    physician_treatment: str                 # Avis médecin
    final_report: str                        # Rapport final
```

---

## 7. Tools et MCP

### patient_tools.py — `get_next_question(question_count)`
Retourne la question à poser selon l'index (0..4). 5 questions prédéfinies cliniquement pertinentes.

### care_tools.py — `recommend_interim_care(orientation_level, red_flags)`
Génère une recommandation prudente (repos, hydratation, surveillance). Ne prescrit aucun médicament avec dosage. Adapte le niveau d'urgence selon l'orientation.

### mcp_client.py — Client MCP
Appelle le serveur MCP via HTTP POST `/tools/call`. En cas d'indisponibilité, utilise un fallback local identique pour assurer la robustesse.

### MCP Server (`mcp_server/server.py`)
Serveur HTTP Python pur (port 8001), 3 tools :
- `check_red_flags` : analyse le texte et détecte les signaux d'alerte
- `get_medical_guidelines` : recommandations selon la condition
- `get_specialist_recommendation` : orientation spécialiste selon niveau

---

## 8. API FastAPI

| Route | Méthode | Description |
|-------|---------|-------------|
| /health | GET | Santé du service |
| /sessions/start | POST | Créer un thread_id |
| /consultation/start | POST | Démarrer avec le cas patient |
| /consultation/answer | POST | Soumettre une réponse patient |
| /consultation/physician-review | POST | Avis médecin |
| /consultation/{thread_id} | GET | État complet |
| /consultation/{thread_id}/report | GET | Rapport final |

L'API utilise `MemorySaver` de LangGraph pour conserver l'état entre les appels. Chaque appel `invoke()` reprend le graphe à partir du dernier checkpoint.

---

## 9. Frontend React

5 écrans successifs correspondant aux étapes du workflow :

1. **Saisie cas patient** — Textarea + boutons scénarios test
2. **Questionnaire** — Barre de progression, historique Q/R, envoi clavier
3. **Synthèse clinique** — Orientation, red flags badges, recommandation
4. **Revue médecin** — Champ avis, récap synthèse, validation
5. **Rapport final** — Affichage monospace, téléchargement .txt

Design : thème médical professionnel sombre, polices DM Sans + DM Mono, animations CSS, sidebar de progression.

---

## 10. Human-in-the-Loop

Le pattern Human-in-the-Loop est implémenté de deux façons :

1. **Patient (question par question)** : après chaque question, `awaiting_patient = True` et le graphe s'arrête. L'API REST reçoit la réponse et relance `invoke()` avec la réponse intégrée.

2. **Médecin traitant** : après la synthèse, `awaiting_physician = True`. Le workflow pause jusqu'à ce que `POST /consultation/physician-review` soit appelé.

Ce pattern illustre comment LangGraph gère les interruptions dans un workflow asynchrone via checkpointing.

---

## 11. Tests réalisés

| Cas | Description | Red Flags | Orientation |
|-----|-------------|-----------|-------------|
| Cas 1 | Toux, fièvre légère, fatigue | 0 | faible |
| Cas 2 | Douleur thoracique, dyspnée, sueurs froides | 3 | élevé |
| Cas 3 | Mal de gorge, nez bouché | 0 | faible |

Pour chaque cas : 5 questions posées, synthèse générée, rapport final produit.

---

## 12. Limites éthiques

- Le système n'émet **jamais** de diagnostic définitif
- Il n'est **pas** un dispositif médical
- Il n'est **pas** homologué ni certifié
- Il **ne prescrit pas** de médicaments
- Tout rapport inclut le disclaimer : _"Ce système ne remplace pas une consultation médicale."_
- Les recommandations restent générales (repos, hydratation, surveillance)

---

## 13. Conclusion

MedAgent AI illustre de manière fonctionnelle et pédagogique l'architecture multi-agents avec LangGraph. Le projet couvre : orchestration via Supervisor, boucle de questions, analyse MCP, Human-in-the-Loop, génération de rapport et interface utilisateur complète.

L'architecture est extensible : ajout de nouveaux agents métiers, persistance BD, export PDF, authentification médecin, etc.
