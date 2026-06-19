"""Plotly chart functions — pure, receive DataFrames or dicts, return figures."""
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

USM_BLUE = "#1C5DA9"
USM_GREEN = "#38AB3F"
USM_TEAL = "#63C2CA"
USM_ORANGE = "#E8892B"
USM_RED = "#C0392B"

RISK_COLORS = {"Bajo": USM_GREEN, "Medio": USM_ORANGE, "Alto": USM_RED}
AREA_COLORS = [USM_BLUE, USM_GREEN, USM_TEAL, USM_ORANGE, USM_RED]


def score_histogram(scores: list[float], title: str = "Distribución Puntaje Global") -> go.Figure:
    fig = px.histogram(
        x=scores,
        nbins=30,
        title=title,
        labels={"x": "Puntaje Global", "count": "Estudiantes"},
        color_discrete_sequence=[USM_BLUE],
    )
    fig.add_vline(x=250, line_dash="dash", line_color=USM_RED, annotation_text="Riesgo alto (<250)")
    fig.add_vline(x=300, line_dash="dash", line_color=USM_ORANGE, annotation_text="Riesgo medio (<300)")
    fig.update_layout(showlegend=False, plot_bgcolor="white", paper_bgcolor="white")
    return fig


def risk_donut(risk_dist: dict) -> go.Figure:
    labels = ["Bajo (≥300)", "Medio (250-299)", "Alto (<250)"]
    values = [risk_dist.get("low", 0), risk_dist.get("medium", 0), risk_dist.get("high", 0)]
    colors = [USM_GREEN, USM_ORANGE, USM_RED]
    fig = go.Figure(go.Pie(
        labels=labels,
        values=values,
        hole=0.45,
        marker_colors=colors,
        textinfo="label+percent",
    ))
    fig.update_layout(title="Distribución de Riesgo", showlegend=True,
                      plot_bgcolor="white", paper_bgcolor="white")
    return fig


def subject_bar(averages: dict, title: str = "Promedio por Área") -> go.Figure:
    areas = ["Lectura Crítica", "Matemáticas", "Sociales", "Ciencias", "Inglés"]
    keys = ["avg_reading", "avg_mathematics", "avg_social", "avg_sciences", "avg_english"]
    values = [averages.get(k) or 0 for k in keys]

    fig = px.bar(
        x=areas,
        y=values,
        title=title,
        labels={"x": "Área", "y": "Promedio"},
        color=areas,
        color_discrete_sequence=AREA_COLORS,
    )
    fig.add_hline(y=50, line_dash="dash", line_color="gray", annotation_text="Umbral nivelación (50)")
    fig.update_layout(showlegend=False, plot_bgcolor="white", paper_bgcolor="white", yaxis_range=[0, 100])
    return fig


def english_levels_bar(levels: dict) -> go.Figure:
    order = ["A-", "A1", "A2", "B1", "B+", "N/D"]
    labels = [l for l in order if l in levels]
    values = [levels[l] for l in labels]
    fig = px.bar(
        x=labels, y=values,
        title="Distribución Nivel de Inglés",
        labels={"x": "Nivel MCER", "y": "Estudiantes"},
        color=labels,
        color_discrete_sequence=[USM_RED, USM_ORANGE, USM_TEAL, USM_GREEN, USM_BLUE, "gray"],
    )
    fig.update_layout(showlegend=False, plot_bgcolor="white", paper_bgcolor="white")
    return fig


def programs_radar(programs: list[dict]) -> go.Figure:
    areas = ["Lectura Crítica", "Matemáticas", "Sociales", "Ciencias", "Inglés"]
    keys = ["avg_reading", "avg_mathematics", "avg_social", "avg_sciences", "avg_english"]
    colors = [USM_BLUE, USM_GREEN, USM_TEAL, USM_ORANGE]
    fig = go.Figure()
    for i, prog in enumerate(programs):
        vals = [prog.get(k) or 0 for k in keys]
        vals.append(vals[0])
        fig.add_trace(go.Scatterpolar(
            r=vals,
            theta=areas + [areas[0]],
            name=prog["program_code"],
            line_color=colors[i % len(colors)],
            fill="toself",
            opacity=0.5,
        ))
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        title="Comparativo por Programa",
        showlegend=True,
    )
    return fig


def territorial_bar(entries: list[dict], title: str) -> go.Figure:
    df = pd.DataFrame(entries).sort_values("count", ascending=True)
    fig = px.bar(
        df, x="avg_global", y="name", orientation="h",
        title=title,
        labels={"avg_global": "Promedio Global", "name": ""},
        color="avg_global",
        color_continuous_scale=[[0, USM_RED], [0.5, USM_ORANGE], [1, USM_GREEN]],
        range_color=[200, 400],
        text="count",
    )
    fig.update_traces(texttemplate="%{text} est.", textposition="outside")
    fig.update_layout(coloraxis_showscale=False, plot_bgcolor="white", paper_bgcolor="white")
    return fig
