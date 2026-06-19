# SICAPA

**Sistema Inteligente de Caracterización y Analítica Predictiva de Admitidos**  
Institución Universitaria de Santa Marta

Extrae automáticamente resultados Saber 11 desde PDFs individuales del ICFES, los consolida en una base de datos PostgreSQL y genera dashboards de caracterización académica y recomendaciones de nivelación.

---

## Requisitos

| Herramienta | Versión mínima |
|---|---|
| Docker Desktop | 4.x |
| Docker Compose | 2.x |
| 4 GB RAM libres | — |

No se necesita Python ni PostgreSQL instalados localmente; todo corre dentro de Docker.

---

## Inicio rápido

```bash
# 1. Clonar el repositorio
git clone <url-del-repo>
cd SICAPA

# 2. Crear el archivo de variables de entorno
cp .env.example .env

# 3. Levantar los tres servicios (backend, frontend, base de datos)
docker-compose up -d --build
```

Una vez que los servicios están corriendo:

| Servicio | URL |
|---|---|
| Dashboard (Streamlit) | http://localhost:8501 |
| API REST (FastAPI) | http://localhost:8000 |
| Documentación API | http://localhost:8000/docs |

Para detener:
```bash
docker compose down
```

Para detener y borrar los datos de la base de datos:
```bash
docker compose down -v
```

---

## Estructura del proyecto

```
SICAPA/
├── backend/                    # FastAPI + SQLAlchemy
│   ├── app/
│   │   ├── api/v1/endpoints/   # Rutas REST
│   │   ├── models/             # Modelos ORM (SQLAlchemy)
│   │   ├── schemas/            # Validación Pydantic
│   │   ├── services/           # Lógica de negocio
│   │   └── config.py           # Variables de entorno
│   ├── alembic/versions/       # Migraciones de base de datos
│   ├── tests/                  # Suite de pruebas (pytest)
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                   # Streamlit
│   ├── pages/                  # 5 páginas del dashboard
│   ├── components/             # Gráficas y tarjetas reutilizables
│   └── utils/api_client.py     # Cliente HTTP hacia el backend
├── data/
│   ├── pdfs/                   # PDFs subidos (en .gitignore)
│   ├── samples/                # PDFs de muestra para pruebas
│   └── exports/                # Reportes CSV/Excel generados
├── docs/
│   ├── specs.md                # Diseño técnico completo
│   ├── manual_usuario.md       # Guía para coordinadores
│   └── pdf_formats/            # Documentación de formatos PDF soportados
├── scripts/
│   └── make_scanned_sample.py  # Genera muestra de PDF escaneado para pruebas
├── docker-compose.yml
└── .env.example
```

---

## Configuración (`.env`)

Copia `.env.example` a `.env` y ajusta según sea necesario:

```env
# Umbrales de nivelación — ajustar según criterio institucional
THRESHOLD_MATHEMATICS=50.0   # Puntaje Matemáticas que activa nivelación
THRESHOLD_READING=50.0       # Puntaje Lectura Crítica que activa nivelación
THRESHOLD_ENGLISH=50.0       # Puntaje Inglés que activa nivelación

# Umbrales de nivel de riesgo por puntaje global (0–500)
RISK_LOW=300                 # >= 300 → riesgo bajo
RISK_MEDIUM=250              # 250–299 → riesgo medio / < 250 → riesgo alto
```

Los umbrales se leen en tiempo de ejecución; no es necesario reconstruir Docker para cambiarlos (reiniciar el contenedor backend sí).

---

## Formatos PDF soportados

| Formato | Identificación | Período | Estado |
|---|---|---|---|
| **B** | `PDF_RESULTADOS_AC*.pdf` | 2020 en adelante | ✅ Soportado |
| **C** | `AC*_1.pdf` | Pre-2020 | ✅ Soportado |
| **A** | Captura de pantalla web | Cualquiera | ❌ Rechazado — pedir PDF oficial |
| Desconocido | — | — | ⚠️ Queda en revisión manual |

> Si el sistema rechaza un PDF de Formato A, indicarle al estudiante que descargue el PDF oficial desde [icfes.gov.co](https://www.icfes.gov.co) → Resultados → Individuales.

---

## Desarrollo local (sin Docker)

```bash
# Levantar solo la base de datos
docker compose up postgres -d

# Backend (desde /backend)
cd backend
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# Frontend (desde /frontend, en otra terminal)
cd frontend
pip install streamlit requests
streamlit run app.py
```

### Ejecutar tests

```bash
cd backend
pytest tests/ -v --tb=short
```

Resultado esperado: **28 passed, 4 skipped**  
(Los 4 skipped son tests de OCR que requieren PaddleOCR instalado + muestra de PDF escaneado)

### Generar muestra de PDF escaneado (para tests OCR)

```bash
# Requiere Docker corriendo (Python 3.12) o instalar pypdfium2 + reportlab
pip install pypdfium2 reportlab
python scripts/make_scanned_sample.py
```

---

## API REST — resumen de endpoints

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/health` | Estado del servicio |
| `POST` | `/api/v1/upload/single` | Subir y procesar un PDF |
| `POST` | `/api/v1/upload/batch` | Subir y procesar múltiples PDFs |
| `GET` | `/api/v1/upload/job/{id}` | Estado de un job de procesamiento |
| `GET` | `/api/v1/students/` | Listar estudiantes (filtros: cohorte, programa, riesgo) |
| `GET` | `/api/v1/students/{id}` | Detalle de un estudiante con recomendaciones |
| `PUT` | `/api/v1/students/{id}/icfes` | Corrección manual de resultados |
| `GET` | `/api/v1/analytics/summary` | KPIs generales + resumen de recomendaciones |
| `GET` | `/api/v1/analytics/by-program` | Promedios por programa académico |
| `GET` | `/api/v1/analytics/territorial` | Distribución por departamento y municipio |
| `GET` | `/api/v1/analytics/nivelacion` | Estudiantes que requieren nivelación |
| `GET` | `/api/v1/analytics/thresholds` | Umbrales activos (leídos de `.env`) |
| `GET` | `/api/v1/programs/` | Listar programas académicos |
| `GET` | `/api/v1/admissions/cohorts` | Listar cohortes disponibles |
| `GET` | `/api/v1/processing-logs/` | Historial de procesamiento de PDFs |
| `GET` | `/api/v1/processing-logs/pending-review` | PDFs que requieren revisión manual |

Documentación interactiva completa (Swagger UI): http://localhost:8000/docs

---

## Recomendaciones de nivelación — tipos generados

| Tipo | Se genera cuando |
|---|---|
| `NIVELACION_MATEMATICAS` | Matemáticas < `THRESHOLD_MATHEMATICS` |
| `NIVELACION_LECTURA` | Lectura Crítica < `THRESHOLD_READING` |
| `NIVELACION_INGLES` | Inglés < `THRESHOLD_ENGLISH` |
| `RIESGO_ACADEMICO` | Puntaje global < `RISK_LOW` (300) |

Prioridad `HIGH` cuando la brecha es ≥ 15 puntos; `MEDIUM` cuando es menor.

---

## Documentación adicional

- [`docs/specs.md`](docs/specs.md) — Diseño técnico completo (modelos, API, reglas de negocio)
- [`docs/manual_usuario.md`](docs/manual_usuario.md) — Guía paso a paso para coordinadores
- [`docs/pdf_formats/`](docs/pdf_formats/) — Patrones regex y ejemplos de cada formato PDF
- [`SICAPA.md`](SICAPA.md) — Brief original del proyecto
