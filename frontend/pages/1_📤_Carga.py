import time
import streamlit as st
from utils.api_client import (
    get_cohorts, get_processing_logs, get_programs,
    upload_batch_pdf, upload_single_pdf, get_job_status, upload_roster,
)

st.set_page_config(page_title="Carga de PDFs — SICAPA", layout="wide")
st.title("📤 Carga de PDFs Saber 11")

# --- Sidebar filters ---
with st.sidebar:
    st.header("Configuración de carga")
    try:
        programs = get_programs()
        prog_options = {p["code"]: f"{p['code']} — {p['name']}" for p in programs}
    except Exception:
        prog_options = {"IDIA": "IDIA", "ITG": "ITG", "IE": "IE"}
    program_code = st.selectbox("Programa", options=list(prog_options.keys()),
                                format_func=lambda k: prog_options[k])
    try:
        cohorts = get_cohorts()
    except Exception:
        cohorts = []
    cohort_options = cohorts + ["Nueva cohorte..."]
    cohort_sel = st.selectbox("Cohorte", options=cohort_options)
    if cohort_sel == "Nueva cohorte...":
        cohort = st.text_input("Nombre de cohorte (ej: 2024-2)", value="2024-2")
    else:
        cohort = cohort_sel

st.divider()

tab_roster, tab_single, tab_batch, tab_logs = st.tabs([
    "👥 Listado de Admitidos", "📄 Individual", "📦 Lote (Batch)", "📋 Historial"
])

# ── Roster upload ─────────────────────────────────────────────────────────
with tab_roster:
    st.subheader("Cargar listado de seleccionados")
    st.info(
        "Sube el reporte de estudiantes exportado desde **Q10** (Excel o CSV) "
        "para registrar los admitidos antes de procesar sus PDFs. "
        "El sistema detecta automáticamente el formato Q10 o el template simple de SICAPA."
    )

    with st.expander("ℹ️ Formatos soportados"):
        st.markdown("""
**Formato Q10** (detección automática por columna `Numero_identificacion`):

| Columna Q10 | Campo SICAPA |
|---|---|
| `Numero_identificacion` | Número documento |
| `Codigo_tipo_identificacion` | Tipo documento (1=CC, 2=TI, 3=CE, 4=PA, 5=PPT, 6=PEP) |
| `Primer_apellido`, `Segundo_apellido`, `Primer_nombre`, `Segundo_nombre` | Nombre completo |
| `Nombre_periodo` | Cohorte (ej: 2026-1) |

**Template simple SICAPA** (columnas mínimas):

`documento_tipo`, `documento_numero`, `nombre_completo`, `cohorte` (opcional si se ingresa abajo)
        """)

    roster_file = st.file_uploader(
        "Selecciona el archivo del listado",
        type=["csv", "xlsx", "xls"],
        key="roster_uploader",
    )

    col_r1, col_r2 = st.columns(2)
    with col_r1:
        roster_cohort_manual = st.text_input(
            "Cohorte (opcional — se detecta del archivo si está disponible)",
            value="",
            placeholder="ej: 2026-1",
        )
    with col_r2:
        st.write("")  # spacing
        st.write("")
        roster_program = program_code  # uses sidebar selection

    if roster_file and st.button("📥 Importar listado", type="primary"):
        with st.spinner("Importando estudiantes..."):
            try:
                result = upload_roster(
                    file_bytes=roster_file.read(),
                    filename=roster_file.name,
                    program_code=roster_program,
                    cohort=roster_cohort_manual.strip() or None,
                )
                cohort_info = result.get("cohort_detected") or cohort
                st.success(
                    f"✅ Importación completada — Cohorte: **{cohort_info}** | Programa: **{roster_program}**"
                )
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Nuevos estudiantes", result.get("created", 0))
                col2.metric("Actualizados", result.get("updated", 0))
                col3.metric("Admisiones creadas", result.get("admissions_created", 0))
                col4.metric("Omitidos", result.get("skipped", 0))

                errors = result.get("errors", [])
                if errors:
                    with st.expander(f"⚠️ {len(errors)} advertencia(s)"):
                        for err in errors:
                            st.warning(err)
            except Exception as e:
                st.error(f"Error al importar: {e}")

# ── Individual upload ──────────────────────────────────────────────────────
with tab_single:
    st.subheader("Cargar un PDF individual")
    st.info("Sube el PDF oficial del ICFES: `PDF_RESULTADOS_AC*.pdf` (Formato B, 2020+)")

    uploaded = st.file_uploader("Selecciona un PDF", type=["pdf"], key="single_uploader")

    if uploaded and st.button("Procesar PDF", type="primary"):
        with st.spinner("Procesando..."):
            try:
                result = upload_single_pdf(
                    file_bytes=uploaded.read(),
                    filename=uploaded.name,
                    cohort=cohort,
                    program_code=program_code,
                )
                status = result.get("status", "")
                if status == "SUCCESS":
                    st.success(f"✅ **{uploaded.name}** procesado correctamente")
                elif status == "PENDING_REVIEW":
                    st.warning(f"⚠️ **{uploaded.name}** requiere revisión manual — ver página Nivelación")
                elif status == "REJECTED":
                    st.error(f"❌ **{uploaded.name}** rechazado: PDF de captura web (Formato A). "
                             "Pide al estudiante descargar desde icfes.gov.co → Resultados → Individuales.")
                elif status == "DUPLICATE":
                    st.info(f"ℹ️ **{uploaded.name}** ya fue procesado anteriormente (archivo duplicado)")
                else:
                    st.error(f"❌ Estado: {status}")
                st.json(result)
            except Exception as e:
                st.error(f"Error al procesar: {e}")

# ── Batch upload ───────────────────────────────────────────────────────────
with tab_batch:
    st.subheader("Cargar múltiples PDFs")
    st.info("Selecciona hasta 500 PDFs. El procesamiento ocurre en segundo plano.")

    uploaded_batch = st.file_uploader(
        "Selecciona PDFs", type=["pdf"], accept_multiple_files=True, key="batch_uploader"
    )

    if uploaded_batch:
        st.write(f"**{len(uploaded_batch)} archivo(s)** seleccionado(s)")

    if uploaded_batch and st.button("Iniciar procesamiento en lote", type="primary"):
        with st.spinner(f"Enviando {len(uploaded_batch)} PDF(s) al servidor..."):
            try:
                files = [(f.name, f.read()) for f in uploaded_batch]
                result = upload_batch_pdf(files, cohort=cohort, program_code=program_code)
                job_id = result.get("job_id")
                st.session_state["batch_job_id"] = job_id
                st.session_state["batch_total"] = result.get("total", len(files))
                st.success(f"Job iniciado — ID: `{job_id}`")
            except Exception as e:
                st.error(f"Error al enviar lote: {e}")

    # Job polling
    job_id = st.session_state.get("batch_job_id")
    if job_id:
        st.divider()
        st.subheader("Estado del job")
        if st.button("🔄 Actualizar estado"):
            st.rerun()

        try:
            job = get_job_status(job_id)
            pct = job.get("percent_complete", 0)
            st.progress(pct / 100, text=f"{pct:.1f}% completado")

            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Total", job.get("total", 0))
            col2.metric("✅ Exitosos", job.get("success", 0))
            col3.metric("⚠️ Revisión", job.get("pending_review", 0))
            col4.metric("❌ Fallidos", job.get("failed", 0) + job.get("rejected", 0))

            if job.get("status") == "PROCESSING":
                st.info("El procesamiento continúa en segundo plano. Actualiza para ver el progreso.")
            else:
                st.success("✅ Lote completado")
                if st.button("Limpiar"):
                    del st.session_state["batch_job_id"]
                    st.rerun()
        except Exception as e:
            st.error(f"No se pudo obtener el estado del job: {e}")

# ── Processing logs ────────────────────────────────────────────────────────
with tab_logs:
    st.subheader("Historial de procesamiento")
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        log_status = st.selectbox("Filtrar por estado",
                                  ["Todos", "SUCCESS", "PENDING_REVIEW", "FAILED", "REJECTED"])
    with col_f2:
        log_cohort = st.text_input("Filtrar por cohorte", "")

    if st.button("🔄 Cargar historial"):
        st.session_state["logs_loaded"] = True

    if st.session_state.get("logs_loaded"):
        try:
            status_filter = None if log_status == "Todos" else log_status
            logs_data = get_processing_logs(
                status=status_filter,
                cohort=log_cohort or None,
            )
            items = logs_data.get("items", logs_data) if isinstance(logs_data, dict) else logs_data
            if items:
                import pandas as pd
                df = pd.DataFrame(items)
                cols_show = ["filename", "status", "cohort", "program_code",
                             "extraction_method", "processing_time_ms", "processed_at", "error_message"]
                cols_show = [c for c in cols_show if c in df.columns]
                st.dataframe(df[cols_show], use_container_width=True)
                st.caption(f"{len(items)} registro(s)")
            else:
                st.info("No hay registros con los filtros seleccionados.")
        except Exception as e:
            st.error(f"Error al cargar historial: {e}")
