# AGENTS.md
# Instrucciones de Agentes de Desarrollo — SICAPA

Este archivo define cómo los subagentes de Claude Code deben operar en este repositorio.
Cada agente tiene un dominio claro para evitar conflictos de responsabilidad.

---

## Contexto del Proyecto

SICAPA es una aplicación local (Windows) con:
- **Backend:** Python 3.12 + FastAPI en `backend/`
- **Frontend:** Streamlit en `frontend/`
- **Base de datos:** PostgreSQL (via Docker)
- **Sin autenticación** — sistema de uso interno universitario
- **Restricción crítica:** CERO dependencias de APIs de IA externas (no OpenAI, no Anthropic API, no Gemini)

Lee `docs/specs.md` antes de cualquier cambio de arquitectura. Lee `SICAPA.md` para entender el dominio del negocio.

---

## Agente 1: `backend-agent`

**Dominio:** `backend/app/` — modelos, schemas, API endpoints, configuración

**Responsabilidades:**
- Modelos SQLAlchemy en `backend/app/models/` — uno por entidad, hereda de `Base`
- Schemas Pydantic v2 en `backend/app/schemas/` — separar Request de Response
- Endpoints FastAPI en `backend/app/api/v1/endpoints/`
- Migraciones Alembic en `backend/alembic/versions/`
- `config.py` con Pydantic `BaseSettings` leyendo desde `.env`

**Reglas:**
- Usar `UUID` como tipo de PK, generado con `default=uuid.uuid4`
- Todos los endpoints retornan `JSONResponse` con código HTTP explícito
- Usar `Depends(get_db)` para inyección de sesión de base de datos
- No escribir lógica de negocio dentro de los endpoints — delegar a `services/`
- Los schemas de Response nunca exponen `raw_data` (campo JSONB interno)
- Cada migración Alembic debe tener `downgrade()` implementado

**Comandos:**
```bash
# Iniciar solo el backend
cd backend && uvicorn app.main:app --reload --port 8000

# Nueva migración
cd backend && alembic revision --autogenerate -m "descripcion"

# Aplicar migraciones
cd backend && alembic upgrade head

# Tests
cd backend && pytest tests/ -v
```

---

## Agente 2: `extractor-agent`

**Dominio:** `backend/app/services/pdf_extractor.py`, `ocr_extractor.py`, `field_parser.py`, `batch_processor.py`

**Responsabilidades:**
- Pipeline pdfplumber para PDFs digitales
- Pipeline PaddleOCR para PDFs escaneados
- Strategy Pattern de parsers por versión de formato (`ParserV2022`, `ParserV2023`, etc.)
- Procesamiento batch con `ThreadPoolExecutor`
- Detección automática de versión de formato PDF

**Reglas:**
- `PDFExtractorService.extract(path)` → devuelve `dict` con texto crudo O lanza `ExtractionError`
- `FieldParserService.parse(text, version)` → devuelve `ParsedResult` dataclass
- Si `pdfplumber` extrae < 50 caracteres (configurable via `PDF_TEXT_MIN_CHARS` en `.env`), activar OCR
- Nunca llamar APIs externas — PaddleOCR corre completamente local
- Los patrones Regex se documentan en `docs/pdf_formats/format_v{año}.md` ANTES de codificarlos
- El `batch_processor` actualiza `PDFProcessingLog.status` en cada paso: QUEUED → PROCESSING → SUCCESS/FAILED
- `MAX_WORKERS` se lee de configuración, default 4

**Al agregar soporte para nuevo formato de año:**
1. Revisar PDF de muestra y documentar en `docs/pdf_formats/format_v{año}.md`
2. Crear clase `ParserV{año}` en `field_parser.py`
3. Agregar lógica de detección en `detect_format_version()`
4. Agregar tests con PDF de muestra en `backend/tests/`

---

## Agente 3: `data-agent`

**Dominio:** `backend/app/services/analytics_service.py`, `recommendation_engine.py`, `backend/app/repositories/`

**Responsabilidades:**
- Consultas analíticas con Pandas sobre datos extraídos de PostgreSQL
- Motor de recomendaciones (reglas de negocio → `Recommendation` records)
- Capa Repository: queries SQLAlchemy reutilizables
- Exportación a CSV/Excel

**Reglas:**
- `AnalyticsService` trabaja con `pd.DataFrame` internamente, retorna dicts/listas serializables
- `risk_level` NUNCA se almacena en BD — se calcula desde `global_score` en el momento de consulta
- Los umbrales de recomendación se leen de `config.py` (no hardcodeados en el engine)
- `RecommendationEngine.generate(icfes_result)` → lista de `RecommendationCreate` schemas
- Los repositories NO contienen lógica de negocio — solo queries
- Agregar índices PostgreSQL para columnas usadas frecuentemente en filtros: `cohort`, `program_id`, `global_score`

**Umbrales actuales (configurables, definitivos en Sprint 5):**
```python
# En config.py — a confirmar con la institución
THRESHOLD_MATHEMATICS = 50
THRESHOLD_READING = 50
THRESHOLD_ENGLISH = 50
RISK_LOW = 300       # global_score >= 300
RISK_MEDIUM = 250    # 250 <= global_score < 300
```

---

## Agente 4: `frontend-agent`

**Dominio:** `frontend/`

**Responsabilidades:**
- Páginas Streamlit en `frontend/pages/`
- Componentes reutilizables en `frontend/components/`
- Cliente HTTP en `frontend/utils/api_client.py`

**Reglas:**
- Todo acceso a datos va por `api_client.py` — el frontend NUNCA conecta directamente a PostgreSQL
- La URL base de la API se lee de `st.secrets` o variable de entorno `API_BASE_URL`
- Usar `st.cache_data(ttl=60)` para consultas analíticas pesadas
- Los gráficos Plotly se definen en `components/charts.py` como funciones puras que reciben DataFrames
- Manejar el estado de jobs de procesamiento con `st.session_state` + polling al endpoint `GET /upload/job/{job_id}`
- Los colores institucionales USM deben usarse en las visualizaciones:
  - Azul institucional: `#1C5DA9`
  - Verde: `#38AB3F`
  - Teal: `#63C2CA`

**Estructura de cada página:**
```python
# Patrón estándar para cada página
import streamlit as st
from utils.api_client import APIClient

st.set_page_config(title="...", layout="wide")
st.title("...")

# Filtros en sidebar
with st.sidebar:
    cohort = st.selectbox(...)

# Contenido principal
data = APIClient.get_summary(cohort=cohort)
# ... componentes
```

---

## Agente 5: `infra-agent`

**Dominio:** `docker-compose.yml`, `.env.example`, `backend/pyproject.toml`, scripts de setup

**Responsabilidades:**
- Configuración Docker Compose (postgres, backend, frontend)
- Gestión de dependencias Python
- Scripts de inicialización de base de datos
- `.gitignore` — asegurar que `data/pdfs/` y `.env` nunca se commiteen

**Reglas:**
- PostgreSQL usa volumen nombrado `sicapa_pgdata` para persistencia entre reinicios
- El backend no arranca hasta que PostgreSQL esté healthy (`depends_on: condition: service_healthy`)
- Las migraciones Alembic corren automáticamente al iniciar el contenedor backend (`CMD alembic upgrade head && uvicorn ...`)
- `data/pdfs/` se monta como volumen bind-mount para persistir PDFs fuera del contenedor
- `.env` NUNCA va al repositorio git — solo `.env.example` con valores de placeholder
- PaddleOCR descarga modelos al primer uso — documentar esto en el README

**Puertos:**
| Servicio | Puerto |
|---|---|
| PostgreSQL | 5432 |
| FastAPI | 8000 |
| Streamlit | 8501 |

---

## Convenciones Globales

### Nombrado
- Archivos Python: `snake_case.py`
- Clases: `PascalCase`
- Variables y funciones: `snake_case`
- Constantes: `UPPER_SNAKE_CASE`
- Tablas PostgreSQL: `snake_case` plural (`students`, `icfes_results`)
- Endpoints API: kebab-case (`/processing-logs/`, `/by-program`)

### Commits
Usar prefijos convencionales:
- `feat:` nueva funcionalidad
- `fix:` corrección de bug
- `data:` cambios en modelos o migraciones
- `test:` tests
- `docs:` documentación
- `infra:` Docker, configuración

### Idioma
- Código (variables, funciones, comentarios): **inglés**
- Mensajes de error que ve el usuario final: **español**
- Documentación (`docs/`): **español**
- Nombres de campos en API JSON: **inglés** (snake_case)

### Tests
- Cada servicio en `backend/app/services/` debe tener tests en `backend/tests/`
- Los tests del extractor usan PDFs de muestra anonimizados en `data/samples/`
- Fixture de base de datos: PostgreSQL en memoria vía `pytest-postgresql` o SQLite solo para unit tests de lógica pura
- Ejecutar con: `cd backend && pytest tests/ -v --tb=short`

---

## Orden de Implementación (Sprints)

| Sprint | Agente principal | Entregable | Formatos PDF |
|---|---|---|---|
| 1 | `infra-agent` + `backend-agent` | Docker Compose, modelos, CRUD básico | — |
| 2 | `extractor-agent` + `backend-agent` | ParserFormatB + endpoint upload/batch | Formato B (2020+) |
| 3 | `extractor-agent` | ParserFormatC (pre-2020) | Formato C |
| 4 | `extractor-agent` | PaddleOCR para PDFs escaneados | B y C escaneados |
| 5 | `frontend-agent` | Dashboard Streamlit + formulario revisión manual | — |
| 6 | `data-agent` | Motor recomendaciones + analytics avanzado | — |
| Futuros | `extractor-agent` | Formatos adicionales según aparezcan | D, E, ... |
| Futuros | `data-agent` | Modelos predictivos ML | — |

**Regla de oro:** No comenzar Sprint N+1 sin que los criterios de aceptación del Sprint N estén verificados. Ver `docs/specs.md` sección 10 para los criterios.

**Regla para nuevos formatos PDF:** Cuando lleguen PDFs que quedan en `PENDING_REVIEW` por formato desconocido, el `extractor-agent` debe: (1) recibir un PDF de muestra, (2) documentar en `docs/pdf_formats/`, (3) implementar el parser, (4) agregar tests, (5) re-procesar el lote pendiente.
