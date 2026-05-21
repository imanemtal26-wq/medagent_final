# MedAgent AI — Système Multi-Agents Médical avec LangGraph

Projet académique : ce système ne remplace pas une consultation médicale.

## Lancement rapide sur VS Code

### 1) Backend FastAPI

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn main:app --reload
```

Ouvrir : http://127.0.0.1:8000/docs

### 2) Frontend React

Dans un deuxième terminal :

```powershell
cd frontend
npm install
npm run dev
```

Ouvrir : http://localhost:5173

### 3) Serveur MCP optionnel

Dans un troisième terminal :

```powershell
cd mcp_server
python server.py
```

Le projet reste fonctionnel même si le serveur MCP n'est pas lancé, grâce au fallback local dans `backend/app/tools/mcp_client.py`.

## Démo à montrer au professeur

1. Démarrer le backend puis ouvrir `/docs`.
2. Démarrer le frontend puis ouvrir `localhost:5173`.
3. Saisir un cas patient.
4. Répondre aux 5 questions.
5. Remplir l'avis du médecin traitant.
6. Afficher le rapport final.

## Scénarios de test

Cas 1 : Patient avec toux sèche, fièvre légère et fatigue depuis 2 jours.

Cas 2 : Patient avec douleur thoracique, difficulté respiratoire et sueurs froides depuis ce matin.

Cas 3 : Patient avec mal de gorge léger, nez bouché et éternuements depuis ce matin, sans fièvre.

## Architecture

```text
START → Supervisor → DiagnosticAgent → END
START → Supervisor → PhysicianReview → END
START → Supervisor → ReportAgent → END
```

Le workflow s'arrête volontairement après chaque étape humaine. L'API relance le graphe après chaque réponse patient ou médecin. Cela respecte le Human-in-the-Loop et évite les boucles infinies.
