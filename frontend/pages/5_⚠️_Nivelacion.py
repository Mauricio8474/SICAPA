import streamlit as st
import pandas as pd
from utils.api_client import (
    get_cohorts, get_nivelacion, get_pending_review,
    get_student, get_students, get_thresholds, update_student_icfes,
)

st.set_page_config(page_title="Nivelación — SICAPA", layout="wide")
st.title("⚠️ Recomendaciones de Nivelación")

# ── Thresholds from API (configurable via .env) ─────────────────────────────
try:
    thresholds = get_thresholds()
    THRESHOLD_MATH = thresholds["threshold_mathematics"]
    THRESHOLD_READING = thresholds["threshold_reading"]
    THRESHOLD_ENGLISH = thresholds["threshold_english"]
    RISK_HIGH = thresholds["risk_medium"]
    RISK_LOW = thresholds["risk_low"]
except Exception:
    THRESHOLD_MATH = THRESHOLD_READING = THRESHOLD_ENGLISH = 50
    RISK_HIGH = 250
    RISK_LOW = 300

with st.sidebar:
    st.header("Filtros")
    try:
        cohorts = get_cohorts()
        cohort = st.selectbox("Cohorte", ["Todas"] + cohorts)
        cohort_filter = None if cohort == "Todas" else cohort
    except Exception:
        cohort_filter = None

    st.divider()
    st.header("Umbrales de nivelación")
    st.caption(f"Matemáticas < {THRESHOLD_MATH:.0f}")
    st.caption(f"Lectura Crítica < {THRESHOLD_READING:.0f}")
    st.caption(f"Inglés < {THRESHOLD_ENGLISH:.0f}")
    st.caption(f"Global < {RISK_HIGH} → Riesgo alto")
    st.caption(f"Global < {RISK_LOW} → Riesgo medio o alto")
    st.info("Umbrales leídos desde la configuración del servidor (.env)")

    if st.button("🔄 Actualizar"):
        st.cache_data.clear()

st.divider()

tab_high_risk, tab_areas, tab_pending = st.tabs(
    ["🔴 Riesgo Alto", "📐 Por Área", "🔎 Revisión Manual"]
)

# ── High risk tab ──────────────────────────────────────────────────────────
with tab_high_risk:
    st.subheader(f"Estudiantes con riesgo alto (global < {RISK_HIGH})")

    @st.cache_data(ttl=60)
    def load_high_risk(cohort):
        return get_students(cohort=cohort, risk_level="high", page_size=200)

    try:
        data = load_high_risk(cohort_filter)
        items = data.get("items", [])
        if not items:
            st.success("No hay estudiantes en riesgo alto con los filtros seleccionados. ✅")
        else:
            df = pd.DataFrame(items)
            cols = ["full_name", "document_number", "program_code", "cohort",
                    "global_score", "municipality"]
            cols = [c for c in cols if c in df.columns]
            df_show = df[cols].rename(columns={
                "full_name": "Nombre", "document_number": "Documento",
                "program_code": "Programa", "cohort": "Cohorte",
                "global_score": "Global", "municipality": "Municipio",
            })
            df_show = df_show.sort_values("Global")
            st.dataframe(df_show, use_container_width=True, height=400)
            st.metric("Total en riesgo alto", len(items))
    except Exception as e:
        st.error(f"Error al cargar datos: {e}")

# ── Areas tab ──────────────────────────────────────────────────────────────
with tab_areas:
    st.subheader("Estudiantes por debajo del umbral en áreas clave")

    @st.cache_data(ttl=60)
    def load_nivelacion(cohort):
        return get_nivelacion(cohort=cohort, page_size=200)

    try:
        niv_data = load_nivelacion(cohort_filter)
        niv_items = niv_data.get("items", [])

        if not niv_items:
            st.success("Ningún estudiante requiere nivelación con los filtros actuales. ✅")
        else:
            df_niv = pd.DataFrame(niv_items)

            col1, col2, col3 = st.columns(3)
            high_risk = sum(1 for s in niv_items if s.get("risk_level") == "high")
            med_risk = sum(1 for s in niv_items if s.get("risk_level") == "medium")
            col1.metric("Total requieren nivelación", len(niv_items))
            col2.metric("🔴 Riesgo alto", high_risk)
            col3.metric("🟡 Riesgo medio", med_risk)

            st.divider()
            st.subheader("Listado de nivelación por área")

            rename = {
                "full_name": "Nombre",
                "document_number": "Documento",
                "program_code": "Programa",
                "cohort": "Cohorte",
                "global_score": "Global",
                "mathematics": "Mat.",
                "reading_critical": "L.Crít.",
                "english": "Inglés",
                "risk_level": "Riesgo",
            }
            show_cols = [c for c in rename if c in df_niv.columns]
            df_show = df_niv[show_cols].rename(columns=rename)
            df_show["Riesgo"] = df_show["Riesgo"].map(
                {"high": "🔴 alto", "medium": "🟡 medio", "low": "🟢 bajo"}
            ).fillna(df_show.get("Riesgo", ""))
            df_show = df_show.sort_values("Global")
            st.dataframe(df_show, use_container_width=True, height=420)

            # Frecuencia de recomendaciones
            st.divider()
            st.subheader("Distribución de recomendaciones")
            all_recos: list[str] = []
            for item in niv_items:
                all_recos.extend(item.get("recommendation_types", []))
            if all_recos:
                from collections import Counter
                freq = Counter(all_recos)
                df_reco = pd.DataFrame(
                    [{"Tipo": k, "Cantidad": v} for k, v in freq.most_common()]
                )
                st.dataframe(df_reco, use_container_width=True)

            # Individual student detail
            st.divider()
            st.subheader("Detalle de estudiante")
            search = st.text_input("Buscar por nombre o documento")
            if search:
                filtered = [s for s in niv_items
                            if search.lower() in s.get("full_name", "").lower()
                            or search in s.get("document_number", "")]
            else:
                filtered = niv_items[:50]

            options = {
                s["student_id"]: f"{s['full_name']} ({s.get('global_score', '?')} pts)"
                for s in filtered
            }
            if options:
                sel_id = st.selectbox("Estudiante", list(options.keys()),
                                      format_func=lambda k: options[k])
                if st.button("Ver detalle completo"):
                    try:
                        detail = get_student(sel_id)
                        icfes = detail.get("icfes_result") or {}
                        recos = detail.get("recommendations") or []
                        if icfes:
                            areas = {
                                "Matemáticas": icfes.get("mathematics"),
                                "Lectura Crítica": icfes.get("reading_critical"),
                                "Sociales": icfes.get("social_citizens"),
                                "Ciencias": icfes.get("natural_sciences"),
                                "Inglés": icfes.get("english"),
                            }
                            thresholds_map = {
                                "Matemáticas": THRESHOLD_MATH,
                                "Lectura Crítica": THRESHOLD_READING,
                                "Inglés": THRESHOLD_ENGLISH,
                            }
                            cols_ui = st.columns(5)
                            for col, (area, score) in zip(cols_ui, areas.items()):
                                thr = thresholds_map.get(area)
                                color = "🟢" if thr is None or (score or 0) >= thr else "🔴"
                                col.metric(area, f"{color} {score or '—'}")

                        if recos:
                            st.warning("**Recomendaciones de nivelación activas:**")
                            for r in recos:
                                icon = "🔴" if r["priority"] == "HIGH" else "🟡"
                                st.write(f"{icon} **{r['recommendation_type']}** — {r.get('reason', '')}")
                        else:
                            st.success("✅ Sin recomendaciones activas")
                    except Exception as e:
                        st.error(f"Error al cargar detalle: {e}")
    except Exception as e:
        st.error(f"Error al cargar datos de nivelación: {e}")

# ── Pending review tab ─────────────────────────────────────────────────────
with tab_pending:
    st.subheader("PDFs en revisión manual (PENDING_REVIEW)")
    st.info("Estos PDFs fueron procesados pero tienen inconsistencias o campos faltantes. "
            "Completa los campos manualmente y guarda.")

    @st.cache_data(ttl=30)
    def load_pending(cohort):
        result = get_pending_review(cohort=cohort)
        return result.get("items", result) if isinstance(result, dict) else result

    try:
        pending = load_pending(cohort_filter)
        if not pending:
            st.success("No hay PDFs pendientes de revisión. ✅")
        else:
            st.metric("PDFs pendientes de revisión", len(pending))
            df_p = pd.DataFrame(pending)
            cols = ["filename", "error_message", "cohort", "program_code",
                    "extraction_method", "processed_at"]
            cols = [c for c in cols if c in df_p.columns]
            st.dataframe(df_p[cols], use_container_width=True)

            st.divider()
            st.subheader("Corrección manual de resultados")
            st.warning("Para corregir un resultado, busca al estudiante por documento y edita sus puntajes.")

            doc_num = st.text_input("Número de documento del estudiante")
            if doc_num and st.button("Buscar estudiante"):
                try:
                    result = get_students(search=doc_num, page_size=5)
                    matches = result.get("items", [])
                    if matches:
                        st.session_state["edit_student"] = matches[0]
                    else:
                        st.error("No se encontró el estudiante con ese documento.")
                except Exception as e:
                    st.error(f"Error al buscar: {e}")

            student = st.session_state.get("edit_student")
            if student:
                st.markdown(f"**{student['full_name']}** — Global actual: {student.get('global_score', '—')}")
                with st.form("manual_edit"):
                    c1, c2, c3 = st.columns(3)
                    global_s = c1.number_input("Global (0–500)", 0, 500, int(student.get("global_score") or 0))
                    c2.markdown("")
                    c3.markdown("")
                    c1, c2, c3, c4, c5 = st.columns(5)
                    math = c1.number_input("Matemáticas", 0.0, 100.0, 0.0, step=0.5)
                    reading = c2.number_input("Lectura Crítica", 0.0, 100.0, 0.0, step=0.5)
                    social = c3.number_input("Sociales", 0.0, 100.0, 0.0, step=0.5)
                    sciences = c4.number_input("Ciencias", 0.0, 100.0, 0.0, step=0.5)
                    english = c5.number_input("Inglés", 0.0, 100.0, 0.0, step=0.5)

                    submitted = st.form_submit_button("💾 Guardar corrección", type="primary")
                    if submitted:
                        try:
                            update_student_icfes(student["id"], {
                                "global_score": global_s,
                                "mathematics": math,
                                "reading_critical": reading,
                                "social_citizens": social,
                                "natural_sciences": sciences,
                                "english": english,
                            })
                            st.success("✅ Resultado actualizado y recomendaciones regeneradas")
                            del st.session_state["edit_student"]
                            st.cache_data.clear()
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error al guardar: {e}")
    except Exception as e:
        st.error(f"Error al cargar revisión manual: {e}")
