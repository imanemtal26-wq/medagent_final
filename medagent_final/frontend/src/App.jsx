import { useState, useRef, useCallback } from "react";

const API = "http://localhost:8000";

// ── API helpers ───────────────────────────────────────────────────
async function apiPost(path, body) {
  const res = await fetch(`${API}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Erreur serveur");
  }
  return res.json();
}

// ── Sidebar Steps ─────────────────────────────────────────────────
const STEPS = [
  { id: 0, label: "Cas patient",       sub: "Saisie initiale",           icon: "👤" },
  { id: 1, label: "Questionnaire",     sub: "5 questions cliniques",     icon: "📋" },
  { id: 2, label: "Synthèse clinique", sub: "Analyse préliminaire",      icon: "🔬" },
  { id: 3, label: "Revue médecin",     sub: "Human-in-the-Loop",         icon: "👨‍⚕️" },
  { id: 4, label: "Rapport final",     sub: "Document structuré",        icon: "📄" },
];

// ── Orientation Badge ─────────────────────────────────────────────
function OrientationBadge({ level }) {
  const map = {
    eleve:  { cls: "badge-red",    label: "🔴 ÉLEVÉ",   },
    modere: { cls: "badge-orange", label: "🟡 MODÉRÉ",  },
    faible: { cls: "badge-green",  label: "🟢 FAIBLE",  },
  };
  const { cls, label } = map[level] || map.faible;
  return <span className={`badge ${cls}`}>{label}</span>;
}

// ── Main App ──────────────────────────────────────────────────────
export default function App() {
  const [step, setStep]         = useState(0);  // current UI step
  const [loading, setLoading]   = useState(false);
  const [error, setError]       = useState(null);

  // Consultation state
  const [patientCase, setPatientCase]           = useState("");
  const [threadId, setThreadId]                 = useState(null);
  const [currentQuestion, setCurrentQuestion]   = useState("");
  const [questionCount, setQuestionCount]       = useState(0);
  const [answers, setAnswers]                   = useState([]);
  const [currentAnswer, setCurrentAnswer]       = useState("");
  const [diagSummary, setDiagSummary]           = useState("");
  const [interimCare, setInterimCare]           = useState("");
  const [redFlags, setRedFlags]                 = useState([]);
  const [orientationLevel, setOrientationLevel] = useState("faible");
  const [physicianInput, setPhysicianInput]     = useState("");
  const [finalReport, setFinalReport]           = useState("");

  const answerRef = useRef(null);

  const clearError = () => setError(null);

  // ── Step 0 → Start consultation ────────────────────────────────
  const handleStartConsultation = async () => {
    if (!patientCase.trim()) return;
    clearError();
    setLoading(true);
    try {
      const data = await apiPost("/consultation/start", { patient_case: patientCase.trim() });
      setThreadId(data.thread_id);
      setCurrentQuestion(data.current_question);
      setQuestionCount(data.question_count || 0);
      setStep(1);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  // ── Step 1 → Submit answer ──────────────────────────────────────
  const handleSubmitAnswer = async () => {
    if (!currentAnswer.trim()) return;
    clearError();
    setLoading(true);

    const newAnswers = [...answers, { question: currentQuestion, answer: currentAnswer.trim() }];
    setAnswers(newAnswers);
    setCurrentAnswer("");

    try {
      const data = await apiPost("/consultation/answer", {
        thread_id: threadId,
        answer: currentAnswer.trim(),
      });

      if (data.status === "question") {
        setCurrentQuestion(data.current_question);
        setQuestionCount(data.question_count);
      } else if (data.status === "physician_review") {
        setDiagSummary(data.diagnostic_summary || "");
        setInterimCare(data.interim_care || "");
        setRedFlags(data.red_flags || []);
        setOrientationLevel(data.orientation_level || "faible");
        setStep(2);
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleAnswerKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmitAnswer();
    }
  };

  // ── Step 2 → Go to physician review ────────────────────────────
  const handleGoToPhysician = () => {
    clearError();
    setStep(3);
  };

  // ── Step 3 → Submit physician review ───────────────────────────
  const handleSubmitPhysician = async () => {
    if (!physicianInput.trim()) return;
    clearError();
    setLoading(true);
    try {
      const data = await apiPost("/consultation/physician-review", {
        thread_id: threadId,
        physician_treatment: physicianInput.trim(),
      });
      setFinalReport(data.final_report || "");
      setStep(4);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  // ── Download report ─────────────────────────────────────────────
  const handleDownloadReport = () => {
    const blob = new Blob([finalReport], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `rapport-medagent-${threadId?.slice(0, 8) || "rapport"}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  // ── Reset ───────────────────────────────────────────────────────
  const handleReset = () => {
    setStep(0); setLoading(false); setError(null);
    setPatientCase(""); setThreadId(null);
    setCurrentQuestion(""); setQuestionCount(0);
    setAnswers([]); setCurrentAnswer("");
    setDiagSummary(""); setInterimCare(""); setRedFlags([]);
    setOrientationLevel("faible"); setPhysicianInput(""); setFinalReport("");
  };

  const progressPercent = ((questionCount) / 5) * 100;

  return (
    <div className="app-layout">
      {/* ── Sidebar ──────────────────────────────────────────────── */}
      <aside className="sidebar">
        <div className="sidebar-logo">
          <div className="logo-mark">
            <div className="logo-icon">🏥</div>
            <span className="logo-text">MedAgent AI</span>
          </div>
          <div className="logo-sub">v1.0 — Académique</div>
        </div>

        <nav className="sidebar-steps">
          {STEPS.map((s) => (
            <div
              key={s.id}
              className={`sidebar-step ${step === s.id ? "active" : ""} ${step > s.id ? "done" : ""}`}
            >
              <div className="step-dot">
                {step > s.id ? "✓" : s.id + 1}
              </div>
              <div className="step-info">
                <div className="step-label">{s.icon} {s.label}</div>
                <div className="step-sublabel">{s.sub}</div>
              </div>
            </div>
          ))}
        </nav>

        <div className="sidebar-footer">
          {threadId && (
            <div style={{ fontFamily: "var(--font-mono)", fontSize: 11, color: "var(--text-muted)", marginBottom: 10 }}>
              SESSION<br />
              <span style={{ color: "var(--primary)" }}>{threadId.slice(0, 16)}…</span>
            </div>
          )}
          <div className="ethical-badge">
            ⚕️ Ce système ne remplace pas une consultation médicale.
          </div>
        </div>
      </aside>

      {/* ── Main ─────────────────────────────────────────────────── */}
      <main className="main-content">
        <div className="content-wrapper">

          {/* ── STEP 0: Patient case input ──────────────────────── */}
          {step === 0 && (
            <>
              <div className="page-header">
                <div className="page-title">Nouvelle consultation</div>
                <div className="page-desc">
                  Système d'orientation clinique préliminaire — LangGraph Multi-Agent
                </div>
              </div>
              <div className="card">
                <div className="card-header">
                  <div className="card-icon blue">👤</div>
                  <div>
                    <div className="card-title">Cas initial du patient</div>
                    <div className="card-subtitle">Décrivez les symptômes principaux</div>
                  </div>
                </div>

                <label>Description du cas patient</label>
                <textarea
                  rows={5}
                  placeholder="Ex : Patient avec toux sèche, fièvre légère et fatigue depuis 2 jours..."
                  value={patientCase}
                  onChange={(e) => setPatientCase(e.target.value)}
                  onKeyDown={(e) => { if (e.key === "Enter" && e.ctrlKey) handleStartConsultation(); }}
                />
                <div className="input-hint">Ctrl + Entrée pour démarrer</div>

                {error && <div className="error-box">❌ {error}</div>}

                <div style={{ marginTop: 24 }}>
                  <button
                    className="btn btn-primary btn-full"
                    onClick={handleStartConsultation}
                    disabled={loading || !patientCase.trim()}
                  >
                    {loading ? (
                      <><span className="spinner" style={{ width: 16, height: 16, borderWidth: 2 }} /> Démarrage…</>
                    ) : (
                      <>▶ Démarrer la consultation</>
                    )}
                  </button>
                </div>
              </div>

              {/* Test scenarios */}
              <div className="card" style={{ marginTop: 16 }}>
                <div className="section-label">Scénarios de test</div>
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  {[
                    { label: "Cas 1 — Respiratoire", text: "Patient avec toux sèche, fièvre légère et fatigue depuis 2 jours." },
                    { label: "Cas 2 — Red flags 🚨", text: "Patient avec douleur thoracique, difficulté respiratoire et sueurs froides depuis ce matin." },
                    { label: "Cas 3 — Bénin",        text: "Patient avec mal de gorge léger, nez bouché et éternuements depuis ce matin, sans fièvre." },
                  ].map((sc) => (
                    <button
                      key={sc.label}
                      className="btn btn-outline"
                      style={{ justifyContent: "flex-start", fontSize: 13, padding: "10px 16px" }}
                      onClick={() => setPatientCase(sc.text)}
                    >
                      <span style={{ color: "var(--text-muted)", marginRight: 8 }}>→</span>
                      {sc.label}
                    </button>
                  ))}
                </div>
              </div>
            </>
          )}

          {/* ── STEP 1: Questionnaire ───────────────────────────── */}
          {step === 1 && (
            <>
              <div className="page-header">
                <div className="page-title">Questionnaire patient</div>
                <div className="page-desc">Le Diagnostic Agent pose 5 questions cliniques</div>
              </div>

              <div className="card">
                <div className="card-header">
                  <div className="card-icon blue">📋</div>
                  <div>
                    <div className="card-title">Questions cliniques</div>
                    <div className="card-subtitle">Répondez précisément à chaque question</div>
                  </div>
                </div>

                {/* Progress */}
                <div className="question-counter">
                  <span className="counter-text">Progression</span>
                  <span className="counter-num">{questionCount}/{5}</span>
                </div>
                <div className="progress-bar-wrap">
                  <div className="progress-bar-fill" style={{ width: `${progressPercent}%` }} />
                </div>

                {/* Previous answers */}
                {answers.length > 0 && (
                  <div className="answers-history">
                    {answers.map((a, i) => (
                      <div key={i} className="answer-item">
                        <div className="answer-q">Q{i + 1} — {a.question}</div>
                        <div className="answer-a">↳ {a.answer}</div>
                      </div>
                    ))}
                  </div>
                )}

                {/* Current question */}
                {loading ? (
                  <div className="loading-wrap" style={{ padding: "24px 0" }}>
                    <div className="spinner" />
                    <div className="loading-text">Analyse en cours…</div>
                  </div>
                ) : currentQuestion ? (
                  <>
                    <div className="question-bubble">
                      {currentQuestion}
                    </div>
                    <label>Votre réponse</label>
                    <textarea
                      ref={answerRef}
                      rows={3}
                      placeholder="Tapez votre réponse… (Entrée pour envoyer, Shift+Entrée pour nouvelle ligne)"
                      value={currentAnswer}
                      onChange={(e) => setCurrentAnswer(e.target.value)}
                      onKeyDown={handleAnswerKeyDown}
                      autoFocus
                    />
                    <div className="input-hint">↵ Entrée pour envoyer &nbsp;|&nbsp; ⇧↵ Nouvelle ligne</div>

                    {error && <div className="error-box">❌ {error}</div>}

                    <div style={{ marginTop: 16 }}>
                      <button
                        className="btn btn-primary btn-full"
                        onClick={handleSubmitAnswer}
                        disabled={!currentAnswer.trim()}
                      >
                        Envoyer la réponse →
                      </button>
                    </div>
                  </>
                ) : null}
              </div>
            </>
          )}

          {/* ── STEP 2: Clinical Synthesis ──────────────────────── */}
          {step === 2 && (
            <>
              <div className="page-header">
                <div className="page-title">Synthèse clinique préliminaire</div>
                <div className="page-desc">Analyse générée par le Diagnostic Agent via LangGraph</div>
              </div>

              <div className="card">
                <div className="card-header">
                  <div className="card-icon green">🔬</div>
                  <div>
                    <div className="card-title">Analyse préliminaire</div>
                    <div className="card-subtitle">Orientation clinique — non diagnostique</div>
                  </div>
                </div>

                {/* Orientation level */}
                <div className="section-label">Niveau d'orientation clinique</div>
                <div className="orientation-card">
                  <span className="orientation-label">Niveau d'alerte détecté</span>
                  <OrientationBadge level={orientationLevel} />
                </div>

                {/* Red flags */}
                {redFlags.length > 0 && (
                  <>
                    <div className="section-divider" />
                    <div className="section-label">Signaux d'alerte (Red Flags — MCP)</div>
                    <div className="red-flags-list">
                      {redFlags.map((rf) => (
                        <span key={rf} className="red-flag-chip">⚠️ {rf}</span>
                      ))}
                    </div>
                  </>
                )}

                {/* Summary */}
                <div className="section-divider" />
                <div className="section-label">Synthèse clinique préliminaire</div>
                <div className="summary-text">{diagSummary}</div>

                {/* Interim care */}
                <div className="section-divider" />
                <div className="section-label">Recommandation intermédiaire</div>
                <div className="summary-text" style={{ borderLeft: "3px solid var(--accent)" }}>
                  {interimCare}
                </div>

                {error && <div className="error-box">❌ {error}</div>}

                <div style={{ marginTop: 24 }}>
                  <button className="btn btn-accent btn-full" onClick={handleGoToPhysician}>
                    👨‍⚕️ Passer à la revue médecin →
                  </button>
                </div>
              </div>
            </>
          )}

          {/* ── STEP 3: Physician Review ────────────────────────── */}
          {step === 3 && (
            <>
              <div className="page-header">
                <div className="page-title">Revue médecin traitant</div>
                <div className="page-desc">Human-in-the-Loop — Validation médicale obligatoire</div>
              </div>

              <div className="card">
                <div className="card-header">
                  <div className="card-icon orange">👨‍⚕️</div>
                  <div>
                    <div className="card-title">Avis du médecin traitant</div>
                    <div className="card-subtitle">Cette étape est obligatoire avant le rapport final</div>
                  </div>
                </div>

                {/* Recap for physician */}
                <div className="section-label">Synthèse transmise au médecin</div>
                <div className="summary-text" style={{ fontSize: 13, maxHeight: 160, overflowY: "auto" }}>
                  {diagSummary}
                </div>

                <div style={{ display: "flex", gap: 10, margin: "14px 0 0" }}>
                  <OrientationBadge level={orientationLevel} />
                  {redFlags.length > 0 && (
                    <span className="badge badge-red">⚠️ {redFlags.length} red flag{redFlags.length > 1 ? "s" : ""}</span>
                  )}
                </div>

                <div className="section-divider" />

                <label>Avis du médecin traitant / Conduite à tenir</label>
                <textarea
                  rows={5}
                  placeholder="Ex : Prescription de repos strict pendant 5 jours, hydratation 2L/jour, paracétamol si fièvre > 38.5°C. Consultation de suivi dans 48h si aggravation..."
                  value={physicianInput}
                  onChange={(e) => setPhysicianInput(e.target.value)}
                />
                <div className="input-hint">L'avis du médecin sera intégré au rapport final.</div>

                {error && <div className="error-box">❌ {error}</div>}

                <div style={{ marginTop: 20 }}>
                  <button
                    className="btn btn-primary btn-full"
                    onClick={handleSubmitPhysician}
                    disabled={loading || !physicianInput.trim()}
                  >
                    {loading ? (
                      <><span className="spinner" style={{ width: 16, height: 16, borderWidth: 2 }} /> Génération du rapport…</>
                    ) : (
                      <>✅ Valider et générer le rapport final</>
                    )}
                  </button>
                </div>
              </div>
            </>
          )}

          {/* ── STEP 4: Final Report ────────────────────────────── */}
          {step === 4 && (
            <>
              <div className="page-header">
                <div className="page-title">Rapport final</div>
                <div className="page-desc">Rapport clinique préliminaire structuré — MedAgent AI</div>
              </div>

              <div className="card">
                <div className="card-header">
                  <div className="card-icon green">📄</div>
                  <div>
                    <div className="card-title">Rapport clinique préliminaire</div>
                    <div className="card-subtitle">Généré par le Report Agent</div>
                  </div>
                </div>

                <div className="report-box">{finalReport}</div>

                <div className="ethical-notice">
                  ⚠️ Ce système ne remplace pas une consultation médicale.<br />
                  Ce rapport est un exercice académique. Il ne constitue pas un acte médical.
                </div>

                <div style={{ display: "flex", gap: 12, marginTop: 20 }}>
                  <button className="btn btn-outline" onClick={handleDownloadReport} style={{ flex: 1 }}>
                    ⬇ Télécharger (.txt)
                  </button>
                  <button className="btn btn-primary" onClick={handleReset} style={{ flex: 1 }}>
                    ↺ Nouvelle consultation
                  </button>
                </div>
              </div>
            </>
          )}

        </div>
      </main>
    </div>
  );
}
