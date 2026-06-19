import streamlit as st
import pandas as pd
from utils.api_client import get_analytics_territorial, get_cohorts
from components.charts import territorial_bar

st.set_page_config(page_title="Territorial — SICAPA", layout="wide")
st.title("🗺️ Distribución Territorial")

with st.sidebar:
    st.header("Filtros")
    try:
        cohorts = get_cohorts()
        cohort = st.selectbox("Cohorte", ["Todas"] + cohorts)
        cohort_filter = None if cohort == "Todas" else cohort
    except Exception:
        cohort_filter = None

    if st.button("🔄 Actualizar"):
        st.cache_data.clear()

st.divider()

@st.cache_data(ttl=60)
def load_territorial(cohort):
    return get_analytics_territorial(cohort=cohort)

try:
    data = load_territorial(cohort_filter)
except Exception as e:
    st.error(f"Error al conectar con la API: {e}")
    st.stop()

by_dept = data.get("by_department", [])
by_muni = data.get("by_municipality", [])

if not by_dept and not by_muni:
    st.info("No hay datos territoriales aún. Los datos de municipio/departamento se extraen "
            "automáticamente del PDF (disponible en Formato B, 2020+).")
    st.stop()

# --- Department section ---
if by_dept:
    st.subheader("Por departamento")
    col_chart, col_table = st.columns([2, 1])

    with col_chart:
        fig_dept = territorial_bar(by_dept, "Promedio Global por Departamento")
        st.plotly_chart(fig_dept, use_container_width=True)

    with col_table:
        df_dept = pd.DataFrame(by_dept).rename(columns={
            "name": "Departamento", "count": "Estudiantes", "avg_global": "Promedio"
        })
        st.dataframe(df_dept.set_index("Departamento"), use_container_width=True)

    st.divider()

# --- Municipality section ---
if by_muni:
    st.subheader("Top municipios de origen")
    col_chart2, col_table2 = st.columns([2, 1])

    with col_chart2:
        fig_muni = territorial_bar(by_muni, "Promedio Global por Municipio (Top 20)")
        st.plotly_chart(fig_muni, use_container_width=True)

    with col_table2:
        df_muni = pd.DataFrame(by_muni).rename(columns={
            "name": "Municipio", "count": "Estudiantes", "avg_global": "Promedio"
        })
        st.dataframe(df_muni.set_index("Municipio"), use_container_width=True)

# --- Key insight ---
st.divider()
if by_dept:
    df_dept_raw = pd.DataFrame(by_dept)
    top = df_dept_raw.sort_values("count", ascending=False).iloc[0]
    best = df_dept_raw.sort_values("avg_global", ascending=False).iloc[0]
    st.info(
        f"**Departamento con más estudiantes:** {top['name']} ({int(top['count'])} est.)  \n"
        f"**Mejor promedio global:** {best['name']} ({best['avg_global']:.1f} pts)"
    )
