import streamlit as st
import pandas as pd
from utils.api_client import get_analytics_by_program, get_cohorts
from components.charts import subject_bar, programs_radar

st.set_page_config(page_title="Por Programa — SICAPA", layout="wide")
st.title("🎓 Comparativo por Programa")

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
def load_by_program(cohort):
    return get_analytics_by_program(cohort=cohort)

try:
    programs = load_by_program(cohort_filter)
except Exception as e:
    st.error(f"Error al conectar con la API: {e}")
    st.stop()

if not programs:
    st.info("No hay datos por programa aún. Los datos de programa requieren vincular estudiantes a "
            "admisiones desde **POST /api/v1/admissions/**.")
    st.stop()

# --- Summary table ---
st.subheader("Resumen por programa")
df = pd.DataFrame(programs)
col_map = {
    "program_code": "Código", "program_name": "Programa", "total": "Estudiantes",
    "avg_global": "Global", "avg_mathematics": "Matemáticas",
    "avg_reading": "Lectura Crítica", "avg_social": "Sociales",
    "avg_sciences": "Ciencias", "avg_english": "Inglés",
}
df_show = df.rename(columns=col_map)
cols_ordered = [c for c in col_map.values() if c in df_show.columns]
st.dataframe(df_show[cols_ordered].set_index("Código"), use_container_width=True)

st.divider()

# --- Radar chart ---
if len(programs) > 1:
    st.subheader("Radar comparativo")
    fig_radar = programs_radar(programs)
    st.plotly_chart(fig_radar, use_container_width=True)

# --- Per-program bar charts ---
st.subheader("Promedio por área — detalle")
cols = st.columns(min(len(programs), 3))
for i, prog in enumerate(programs):
    with cols[i % len(cols)]:
        st.markdown(f"**{prog['program_code']}** — {prog.get('program_name', '')}")
        st.caption(f"{prog.get('total', 0)} estudiantes · Global: {prog.get('avg_global') or '—'}")
        fig = subject_bar(prog, title="")
        fig.update_layout(height=300, margin=dict(t=10, b=10))
        st.plotly_chart(fig, use_container_width=True)

# --- Ranking table ---
st.divider()
st.subheader("Ranking por puntaje global promedio")
df_rank = df.sort_values("avg_global", ascending=False)
for _, row in df_rank.iterrows():
    g = row.get("avg_global") or 0
    color = "🟢" if g >= 300 else "🟡" if g >= 250 else "🔴"
    st.markdown(
        f"{color} **{row['program_code']}** — {row.get('program_name', '')}  "
        f"· Global: **{g:.1f}** · {int(row.get('total', 0))} est."
    )
