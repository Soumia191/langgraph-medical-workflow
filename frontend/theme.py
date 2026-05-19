"""Thème visuel OrientClinic — distinct du template Streamlit par défaut."""

BRAND_NAME = "OrientClinic"
BRAND_TAGLINE = "Parcours intelligent d'orientation clinique préliminaire"
DISCLAIMER = "Ce système ne remplace pas une consultation médicale."


def inject_css() -> None:
    import streamlit as st

    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400;0,9..40,600;0,9..40,700;1,9..40,400&display=swap');

        html, body, [class*="css"] {
            font-family: 'DM Sans', sans-serif;
        }

        #MainMenu, footer, header { visibility: hidden; }

        .block-container {
            padding-top: 1.2rem;
            max-width: 1100px;
        }

        .oc-hero {
            background: linear-gradient(135deg, #0f766e 0%, #134e4a 45%, #1e3a5f 100%);
            border-radius: 20px;
            padding: 2rem 2.2rem;
            color: #f0fdfa;
            margin-bottom: 1.5rem;
            box-shadow: 0 12px 40px rgba(15, 118, 110, 0.25);
        }
        .oc-hero h1 {
            font-size: 2rem;
            font-weight: 700;
            margin: 0 0 0.35rem 0;
            letter-spacing: -0.02em;
        }
        .oc-hero p {
            margin: 0;
            opacity: 0.92;
            font-size: 1.05rem;
        }
        .oc-badge {
            display: inline-block;
            background: rgba(255,255,255,0.15);
            border: 1px solid rgba(255,255,255,0.3);
            border-radius: 999px;
            padding: 0.25rem 0.85rem;
            font-size: 0.78rem;
            margin-top: 0.75rem;
        }

        .oc-stepper {
            display: flex;
            gap: 0.5rem;
            flex-wrap: wrap;
            margin-bottom: 1.5rem;
        }
        .oc-step {
            flex: 1;
            min-width: 120px;
            text-align: center;
            padding: 0.65rem 0.5rem;
            border-radius: 12px;
            font-size: 0.8rem;
            font-weight: 600;
            border: 2px solid #ccfbf1;
            background: #fff;
            color: #5eead4;
        }
        .oc-step.done {
            border-color: #0d9488;
            background: #ecfdf5;
            color: #0f766e;
        }
        .oc-step.active {
            border-color: #0d9488;
            background: #0d9488;
            color: #fff;
            box-shadow: 0 4px 14px rgba(13, 148, 136, 0.35);
        }

        .oc-card {
            background: #fff;
            border: 1px solid #99f6e4;
            border-radius: 16px;
            padding: 1.25rem 1.4rem;
            margin-bottom: 1rem;
            box-shadow: 0 2px 12px rgba(13, 148, 136, 0.06);
        }
        .oc-card-accent {
            border-left: 4px solid #0d9488;
        }
        .oc-card-warn {
            border-left: 4px solid #f59e0b;
            background: #fffbeb;
        }

        .oc-q-number {
            width: 42px;
            height: 42px;
            border-radius: 50%;
            background: linear-gradient(145deg, #14b8a6, #0d9488);
            color: white;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            font-size: 1.1rem;
            float: left;
            margin-right: 1rem;
        }

        .oc-agent-pill {
            display: inline-block;
            padding: 0.2rem 0.6rem;
            border-radius: 8px;
            font-size: 0.72rem;
            font-weight: 600;
            margin: 0.15rem;
        }
        .oc-agent-supervisor { background: #e0e7ff; color: #3730a3; }
        .oc-agent-diagnostic { background: #ccfbf1; color: #0f766e; }
        .oc-agent-physician { background: #fef3c7; color: #b45309; }
        .oc-agent-report { background: #fce7f3; color: #9d174d; }

        .oc-report-box {
            background: #f8fafc;
            border: 1px solid #cbd5e1;
            border-radius: 12px;
            padding: 1.5rem;
            font-size: 0.92rem;
            line-height: 1.6;
            white-space: pre-wrap;
        }

        div[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #f0fdfa 0%, #ecfeff 100%);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero() -> None:
    import streamlit as st

    st.markdown(
        f"""
        <div class="oc-hero">
            <h1>{BRAND_NAME}</h1>
            <p>{BRAND_TAGLINE}</p>
            <span class="oc-badge">LangGraph · Multi-agents · Human-in-the-Loop</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_stepper(current: str) -> None:
    import streamlit as st

    steps = [
        ("patient", "Accueil"),
        ("questions", "Entretien"),
        ("physician", "Validation"),
        ("report", "Rapport"),
    ]
    idx_current = next(i for i, (k, _) in enumerate(steps) if k == current)
    html_parts = ['<div class="oc-stepper">']
    for i, (key, label) in enumerate(steps):
        cls = "oc-step"
        if i < idx_current:
            cls += " done"
        elif i == idx_current:
            cls += " active"
        html_parts.append(f'<div class="{cls}">{i + 1}. {label}</div>')
    html_parts.append("</div>")
    st.markdown("".join(html_parts), unsafe_allow_html=True)


def agent_status_badge(phase: str, interrupted: bool) -> str:
    if phase in ("collecting", "awaiting_patient") or (
        interrupted and phase == "awaiting_patient"
    ):
        return "diagnostic"
    if phase in ("interim", "physician") or interrupted:
        return "physician"
    if phase in ("report", "done"):
        return "report"
    return "supervisor"
