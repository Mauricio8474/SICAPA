import streamlit as st
import pandas as pd
from utils.api_client import get_analytics_summary, get_cohorts, get_programs, get_students
from components.charts import score_histogram, risk_donut, subject_bar, english_levels_bar
from components.kpi_cards import summary_kpis, subject_kpis

st.set_page_config(page_title="Dashboard — SICAPA", layout="wide")
st.title("📊 Dashboard General")

# --- Sidebar filters ---
with st.sidebar:
    st.header("Filtros")
    try:
        cohorts = get_cohorts()
        cohort = st.selectbox("Cohorte", ["Todas"] + cohorts)
        cohort_filter = None if cohort == "Todas" else cohort
    except Exception:
        cohort_filter = None
        st.warning("No se pudieron cargar las cohortes")

    try:
        programs = get_programs()
        prog_options = {"Todos": None} | {p["code"]: p["code"] for p in programs}
        prog_sel = st.selectbox("Programa", list(prog_options.keys()))
        program_filter = prog_options[prog_sel]
    except Exception:
        program_filter = None

    if st.button("🔄 Actualizar"):
        st.cache_data.clear()

st.divider()

# --- Load data ---
@st.cache_data(ttl=60)
def load_summary(cohort, program):
    return get_analytics_summary(cohort=cohort, program_code=program)

@st.cache_data(ttl=60)
def load_students_all(cohort, program):
    result = get_students(cohort=cohort, program_code=program, page=1, page_size=200)
    return result

try:
    summary = load_summary(cohort_filter, program_filter)
except Exception as e:
    st.error(f"No se pudo conectar con la API: {e}")
    st.stop()

if summary.get("total_processed", 0) == 0:
    st.info("No hay datos procesados aún. Ve a **📤 Carga** para subir PDFs de Saber 11.")
    st.stop()

# --- KPI cards ---
summary_kpis(summary)
st.divider()

st.subheader("Promedio por área")
subject_kpis(summary)
st.divider()

# --- Charts row 1 ---
col_left, col_right = st.columns(2)

with col_left:
    fig_risk = risk_donut(summary.get("risk_distribution", {}))
    st.plotly_chart(fig_risk, use_container_width=True)

with col_right:
    fig_areas = subject_bar(summary, "Promedio por Área (0–100)")
    st.plotly_chart(fig_areas, use_container_width=True)

# --- Charts row 2 ---
col_hist, col_eng = st.columns(2)

with col_hist:
    try:
        students_data = load_students_all(cohort_filter, program_filter)
        items = students_data.get("items", [])
        scores = [s["global_score"] for s in items if s.get("global_score") is not None]
        if scores:
            fig_hist = score_histogram(scores)
            st.plotly_chart(fig_hist, use_container_width=True)
        else:
            st.info("Sin datos de puntajes para histograma")
    except Exception:
        st.info("No se pudo cargar el histograma")

with col_eng:
    levels = summary.get("english_levels", {})
    if any(v > 0 for v in levels.values()):
        fig_eng = english_levels_bar(levels)
        st.plotly_chart(fig_eng, use_container_width=True)

# --- Student table ---
st.divider()
st.subheader("Listado de estudiantes")

search = st.text_input("Buscar por nombre o documento", "")
risk_filter = st.selectbox("Riesgo", ["Todos", "high", "medium", "low"])

@st.cache_data(ttl=60)
def load_table(cohort, program, search, risk):
    return get_students(
        cohort=cohort, program_code=program,
        search=search or None,
        risk_level=None if risk == "Todos" else risk,
        page_size=100,
    )

try:
    table_data = load_table(cohort_filter, program_filter, search, risk_filter)
    items = table_data.get("items", [])
    if items:
        df = pd.DataFrame(items)
        cols = ["full_name", "document_number", "program_code", "cohort",
                "global_score", "risk_level", "municipality"]
        cols = [c for c in cols if c in df.columns]
        col_names = {
            "full_name": "Nombre", "document_number": "Documento",
            "program_code": "Programa", "cohort": "Cohorte",
            "global_score": "Global", "risk_level": "Riesgo", "municipality": "Municipio",
        }
        df = df[cols].rename(columns=col_names)
        st.dataframe(df, use_container_width=True, height=400)
        st.caption(f"Mostrando {len(items)} de {table_data.get('total', len(items))} estudiantes")
    else:
        st.info("No hay estudiantes con los filtros seleccionados.")
except Exception as e:
    st.error(f"Error al cargar estudiantes: {e}")
