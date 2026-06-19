"""KPI card helpers — render metric tiles with color coding."""
import streamlit as st

USM_BLUE = "#1C5DA9"
USM_GREEN = "#38AB3F"
USM_ORANGE = "#E8892B"
USM_RED = "#C0392B"


def risk_color(score: float | None) -> str:
    if score is None:
        return "gray"
    if score >= 300:
        return USM_GREEN
    if score >= 250:
        return USM_ORANGE
    return USM_RED


def summary_kpis(summary: dict) -> None:
    total = summary.get("total_processed", 0)
    avg_g = summary.get("avg_global")
    risk = summary.get("risk_distribution", {})

    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("Total procesados", total)
    with col2:
        val = f"{avg_g:.1f}" if avg_g else "—"
        st.metric("Promedio global", val, help="Puntaje global medio (0–500)")
    with col3:
        low = risk.get("low", 0)
        pct = f"{low/total*100:.0f}%" if total else "—"
        st.metric("Riesgo bajo ✅", f"{low} ({pct})", help="Puntaje ≥ 300")
    with col4:
        med = risk.get("medium", 0)
        pct = f"{med/total*100:.0f}%" if total else "—"
        st.metric("Riesgo medio ⚠️", f"{med} ({pct})", help="250 ≤ puntaje < 300")
    with col5:
        high = risk.get("high", 0)
        pct = f"{high/total*100:.0f}%" if total else "—"
        st.metric("Riesgo alto 🔴", f"{high} ({pct})", help="Puntaje < 250")


def subject_kpis(summary: dict) -> None:
    areas = [
        ("Lectura Crítica", "avg_reading"),
        ("Matemáticas", "avg_mathematics"),
        ("Sociales", "avg_social"),
        ("Ciencias", "avg_sciences"),
        ("Inglés", "avg_english"),
    ]
    cols = st.columns(5)
    for col, (label, key) in zip(cols, areas):
        val = summary.get(key)
        txt = f"{val:.1f}" if val else "—"
        delta_color = "normal" if (val or 0) >= 50 else "inverse"
        col.metric(label, txt, delta=None, help="Promedio de área (0–100)")
