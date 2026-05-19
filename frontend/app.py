"""
OrientClinic — Interface Streamlit personnalisée.

Parcours en 4 phases avec design distinct, modèles de cas,
fil d'entretien Q/R et panneau agents LangGraph.
"""

from __future__ import annotations

import os
import sys
from datetime import datetime
from pathlib import Path

import requests
import streamlit as st

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from frontend.theme import (
    BRAND_NAME,
    DISCLAIMER,
    agent_status_badge,
    inject_css,
    render_hero,
    render_stepper,
)

API_URL = os.environ.get("API_URL", "http://127.0.0.1:8000").rstrip("/")

DEMO_CASES = {
    "Respiratoire": (
        "Toux sèche et mal de gorge depuis 3 jours, légère fièvre, "
        "pas de douleur thoracique ni d'essoufflement."
    ),
    "Signaux d'alerte": (
        "Douleur thoracique intense et difficulté à respirer depuis environ une heure."
    ),
    "Épisode bénin": (
        "Fatigue légère après une semaine très chargée, sans fièvre ni douleur."
    ),
}

AGENT_LABELS = {
    "supervisor": ("Supervisor", "oc-agent-supervisor"),
    "diagnostic": ("DiagnosticAgent", "oc-agent-diagnostic"),
    "physician": ("PhysicianReview", "oc-agent-physician"),
    "report": ("ReportAgent", "oc-agent-report"),
}

st.set_page_config(
    page_title=f"{BRAND_NAME} — Orientation clinique",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_css()


def _api_error_message(exc: requests.RequestException) -> str:
    if isinstance(exc, requests.HTTPError) and exc.response is not None:
        try:
            detail = exc.response.json().get("detail", "")
            if detail:
                return str(detail)
        except Exception:
            pass
        if exc.response.status_code == 404:
            return (
                f"Erreur 404 sur {exc.response.url}. "
                "Vérifiez que le backend tourne : "
                "`uvicorn backend.app.api:app --reload --port 8000`"
            )
    return str(exc)


def check_backend() -> bool:
    try:
        r = requests.get(f"{API_URL}/health", timeout=3)
        return r.status_code == 200 and r.json().get("service") == "medical-multi-agent"
    except requests.RequestException:
        return False


def api_post(path: str, json_body: dict) -> dict:
    path = path if path.startswith("/") else f"/{path}"
    r = requests.post(f"{API_URL}{path}", json=json_body, timeout=60)
    r.raise_for_status()
    return r.json()


def api_get(path: str) -> dict:
    path = path if path.startswith("/") else f"/{path}"
    r = requests.get(f"{API_URL}{path}", timeout=30)
    r.raise_for_status()
    return r.json()


def reset_consultation_ui() -> None:
    for key in ("thread_id", "consultation", "qa_history", "initial_symptoms", "report_payload"):
        st.session_state.pop(key, None)
    st.session_state.step = "patient"


def init_session() -> None:
    defaults = {
        "thread_id": None,
        "step": "patient",
        "consultation": None,
        "qa_history": [],
        "initial_symptoms": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def render_agent_panel(state: dict | None) -> None:
    phase = (state or {}).get("phase", "—")
    interrupted = (state or {}).get("interrupted", False)
    active = agent_status_badge(phase, interrupted)

    st.markdown("##### Agents LangGraph actifs")
    for key, (label, css) in AGENT_LABELS.items():
        opacity = "1" if key == active else "0.45"
        st.markdown(
            f'<span class="oc-agent-pill {css}" style="opacity:{opacity}">● {label}</span>',
            unsafe_allow_html=True,
        )

    if st.session_state.thread_id:
        st.caption("Session")
        st.code(st.session_state.thread_id[:18] + "…", language=None)

    if state:
        st.metric("Questions répondues", f"{state.get('question_count', 0)} / 5")
        st.caption(f"Phase : `{phase}`")


def render_qa_timeline() -> None:
    if not st.session_state.qa_history:
        return
    st.markdown("##### Fil de l'entretien")
    for i, item in enumerate(st.session_state.qa_history, 1):
        with st.expander(f"Échange {i}", expanded=(i == len(st.session_state.qa_history))):
            st.markdown(f"**Q :** {item['q']}")
            st.markdown(f"**R :** {item['a']}")


init_session()

if not check_backend():
    st.error(
        f"Backend inaccessible sur **{API_URL}**. "
        "Lancez dans un autre terminal :\n\n"
        "`$env:PYTHONPATH=\".\"; uvicorn backend.app.api:app --reload --port 8000`"
    )
    st.stop()

render_hero()

step = st.session_state.step
render_stepper(step)

col_main, col_side = st.columns([2.2, 1], gap="large")

with col_side:
    st.markdown(
        f'<div class="oc-card oc-card-warn"><strong>⚠️ Éthique</strong><br/>{DISCLAIMER}</div>',
        unsafe_allow_html=True,
    )
    state_for_panel = st.session_state.consultation
    if st.session_state.step != "patient" and st.session_state.thread_id:
        try:
            state_for_panel = api_get(f"/consultation/{st.session_state.thread_id}")
        except requests.RequestException:
            pass
    render_agent_panel(state_for_panel)
    render_qa_timeline()

with col_main:
    # ─── Phase 1 : Accueil ─────────────────────────────────────────
    if step == "patient":
        st.markdown(
            '<div class="oc-card oc-card-accent"><h3 style="margin-top:0">'
            "Décrivez votre situation</h3>"
            "<p style='color:#64748b;margin-bottom:0'>"
            "Notre chaîne multi-agents collectera <strong>5 informations ciblées</strong> "
            "puis proposera une orientation préliminaire validée par un médecin.</p></div>",
            unsafe_allow_html=True,
        )

        picked = st.radio(
            "Charger un exemple (optionnel)",
            ["Aucun"] + list(DEMO_CASES.keys()),
            horizontal=True,
            label_visibility="collapsed",
        )
        default_text = DEMO_CASES.get(picked, "") if picked != "Aucun" else ""

        symptoms = st.text_area(
            "Votre message",
            value=default_text,
            height=140,
            placeholder="Décrivez symptômes, durée, intensité…",
            label_visibility="collapsed",
        )

        c1, c2 = st.columns(2)
        with c1:
            start = st.button("▶ Lancer le parcours OrientClinic", type="primary", use_container_width=True)
        with c2:
            st.caption(f"Backend : `{API_URL}`")

        if start:
            if len(symptoms.strip()) < 3:
                st.error("Minimum 3 caractères pour démarrer.")
            else:
                try:
                    session = api_post("/sessions/start", {})
                    tid = session["thread_id"]
                    state = api_post(
                        "/consultation/start",
                        {"thread_id": tid, "symptoms": symptoms.strip()},
                    )
                    st.session_state.thread_id = tid
                    st.session_state.consultation = state
                    st.session_state.initial_symptoms = symptoms.strip()
                    st.session_state.qa_history = []
                    st.session_state.step = "questions"
                    st.rerun()
                except requests.RequestException as e:
                    st.error(_api_error_message(e))

    # ─── Phase 2 : Entretien (5 questions) ───────────────────────────
    elif step == "questions":
        thread_id = st.session_state.thread_id
        state = st.session_state.consultation or api_get(f"/consultation/{thread_id}")

        count = state.get("question_count", 0)
        pending = state.get("pending_question")
        total = 5

        if state.get("diagnostic_summary"):
            st.session_state.consultation = state
            st.session_state.step = "physician"
            st.rerun()

        pct = count / total
        st.progress(pct, text=f"Entretien structuré — {count} sur {total} réponses enregistrées")

        cols = st.columns(5)
        for i in range(total):
            with cols[i]:
                done = i < count
                st.markdown(
                    f"<div style='text-align:center;font-weight:700;color:"
                    f"{'#0d9488' if done else '#cbd5e1'};'>{i + 1}</div>",
                    unsafe_allow_html=True,
                )

        if pending:
            st.markdown(
                f'<div class="oc-card"><div class="oc-q-number">{count + 1}</div>'
                f"<div style='overflow:hidden'><h4 style='margin:0 0 0.5rem 0'>Question en cours</h4>"
                f"<p style='margin:0;color:#334155'>{pending}</p></div>",
                unsafe_allow_html=True,
            )

            with st.form("answer_form", clear_on_submit=True):
                answer = st.text_input("Votre réponse", placeholder="Saisissez votre réponse ici…")
                submitted = st.form_submit_button("Valider cette réponse →", type="primary")

            if submitted:
                if not answer.strip():
                    st.warning("Réponse vide — merci de préciser.")
                else:
                    try:
                        new_state = api_post(
                            "/consultation/resume",
                            {"thread_id": thread_id, "patient_answer": answer.strip()},
                        )
                        st.session_state.qa_history.append({"q": pending, "a": answer.strip()})
                        st.session_state.consultation = new_state
                        if new_state.get("diagnostic_summary"):
                            st.session_state.step = "physician"
                        st.rerun()
                    except requests.RequestException as e:
                        msg = _api_error_message(e)
                        st.error(msg)
                        if "Session inconnue" in msg or "expirée" in msg:
                            if st.button("Recommencer (backend redémarré ?)"):
                                reset_consultation_ui()
                                st.rerun()
        else:
            with st.spinner("Préparation de la prochaine question par DiagnosticAgent…"):
                try:
                    new_state = api_get(f"/consultation/{thread_id}")
                    st.session_state.consultation = new_state
                    st.rerun()
                except requests.RequestException as e:
                    st.error(_api_error_message(e))

    # ─── Phase 3 : Validation médecin (HITL) ─────────────────────────
    elif step == "physician":
        thread_id = st.session_state.thread_id
        state = st.session_state.consultation or api_get(f"/consultation/{thread_id}")

        left, right = st.columns(2)
        with left:
            st.markdown("#### Synthèse clinique préliminaire")
            st.markdown(
                f'<div class="oc-card">{state.get("diagnostic_summary", "—")}</div>',
                unsafe_allow_html=True,
            )
        with right:
            st.markdown("#### Recommandation intermédiaire")
            st.markdown(
                f'<div class="oc-card oc-card-accent">'
                f'{state.get("interim_care", "—")}</div>',
                unsafe_allow_html=True,
            )

        st.markdown("---")
        st.markdown("#### 👨‍⚕️ Espace médecin — Human-in-the-Loop")

        treatment = st.text_area(
            "Instructions / traitement proposé par le professionnel",
            height=100,
            placeholder="Ex. : surveillance 48 h, hydratation, consultation si aggravation…",
        )

        if st.button("✓ Valider et produire le rapport final", type="primary"):
            if len(treatment.strip()) < 3:
                st.error("Les instructions du médecin sont obligatoires.")
            else:
                try:
                    new_state = api_post(
                        "/consultation/resume",
                        {"thread_id": thread_id, "physician_treatment": treatment.strip()},
                    )
                    st.session_state.consultation = new_state
                    st.session_state.step = "report"
                    st.rerun()
                except requests.RequestException as e:
                    msg = _api_error_message(e)
                    st.error(msg)
                    if "Session inconnue" in msg or "expirée" in msg:
                        if st.button("Recommencer la consultation"):
                            reset_consultation_ui()
                            st.rerun()

    # ─── Phase 4 : Rapport ───────────────────────────────────────────
    elif step == "report":
        thread_id = st.session_state.thread_id
        report_text = ""

        try:
            if "report_payload" not in st.session_state:
                st.session_state.report_payload = api_get(f"/consultation/{thread_id}/report")
            report_text = st.session_state.report_payload.get("final_report", "")
        except requests.RequestException:
            state = api_get(f"/consultation/{thread_id}")
            report_text = state.get("final_report", "")

        st.success("Parcours terminé — rapport d'orientation disponible")

        st.download_button(
            label="⬇ Télécharger le rapport (.txt)",
            data=report_text,
            file_name=f"orientclinic_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
            mime="text/plain",
        )

        st.markdown(
            f'<div class="oc-report-box">{report_text}</div>',
            unsafe_allow_html=True,
        )

        st.error(f"**Avertissement :** {DISCLAIMER}")

        if st.button("🔄 Nouveau parcours patient", use_container_width=True):
            reset_consultation_ui()
            st.rerun()

# Sidebar : infos projet (différenciation soutenance)
with st.sidebar:
    st.markdown(f"### À propos de {BRAND_NAME}")
    st.markdown(
        """
        **Workflow**
        1. Supervisor oriente le flux  
        2. DiagnosticAgent × 5 questions  
        3. PhysicianReview (HITL)  
        4. ReportAgent → rapport final  

        **Stack** : LangGraph · FastAPI · MCP · Streamlit
        """
    )
    st.divider()
    if st.session_state.get("initial_symptoms"):
        st.markdown("**Motif initial**")
        st.caption(st.session_state.initial_symptoms[:200])
    st.caption(f"API · {API_URL}")
