import streamlit as st
from utils.api_client import health

st.set_page_config(
    page_title="SICAPA",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("🎓 SICAPA")
st.caption("Sistema Inteligente de Caracterización y Analítica Predictiva de Admitidos")
st.caption("Institución Universitaria de Santa Marta")

st.divider()

try:
    status = health()
    st.success(f"✅ API conectada — versión {status.get('version', '?')}")
except Exception as e:
    st.error(f"❌ No se puede conectar a la API: {e}")
    st.info("Verifique que el backend esté corriendo en `http://localhost:8000`")
    st.stop()

st.markdown("""
### Navegación

Usa el menú lateral para acceder a cada módulo:

| Página | Descripción |
|---|---|
| 📤 Carga | Subir PDFs de resultados Saber 11 |
| 📊 Dashboard | Indicadores generales de la cohorte |
| 🎓 Por Programa | Comparativo entre programas |
| 🗺️ Territorial | Distribución por municipio y departamento |
| ⚠️ Nivelación | Estudiantes con recomendaciones de nivelación |
""")
