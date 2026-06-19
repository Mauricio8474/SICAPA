# docs/specs.md
# SICAPA — Software Design Document (SDD) v1.0

**Sistema Inteligente de Caracterización y Analítica Predictiva de Admitidos**
Institución Universitaria de Santa Marta

| Campo | Valor |
|---|---|
| Versión | 1.0 |
| Estado | BORRADOR |
| Autor | Arquitecto SICAPA |
| Fecha | 2026-06-17 |
| Sprint objetivo | MVP Sprint 1–4 |

---

## 1. Propósito y Alcance

SICAPA automatiza la extracción de resultados Saber 11 desde reportes PDF individuales del ICFES, los consolida en una base de datos PostgreSQL y expone dashboards de caracterización académica para coordinadores de los programas:

- Ingeniería de Datos e Inteligencia Artificial (IDIA)
- Ingeniería Topográfica y Geomática (ITG)
- Ingeniería Eléctrica (IE)

**Fuera de alcance (MVP):** autenticación de usuarios, modelos predictivos ML, integración con sistemas académicos externos.

---

## 2. Contexto y Restricciones

| Restricción | Decisión |
|---|---|
| Sin APIs de IA externas | pdfplumber + PaddleOCR local |
| Windows 11, computador local | Docker Compose para aislar dependencias |
| ~3000 PDFs por semestre | Procesamiento batch async con ThreadPoolExecutor |
| Sin datos históricos previos | No se requiere migración |
| Sin autenticación | Sistema de uso interno, single-user |
| Formatos PDF cambian por año | Estrategia de parsers versionados (v2022, v2023, v2024) |

---

## 3. Arquitectura del Sistema

### 3.1 Diagrama de Componentes

```mermaid
graph TB
    subgraph Frontend["Frontend — Streamlit :8501"]
        UI_Carga["Página Carga PDF"]
        UI_Dashboard["Dashboard General"]
        UI_Programa["Vista por Programa"]
        UI_Territorial["Vista Territorial"]
        UI_Nivelacion["Vista Nivelación"]
    end

    subgraph Backend["Backend — FastAPI :8000"]
        API["API REST /api/v1"]
        subgraph Services["Capa de Servicios"]
            SVC_Extract["PDFExtractorService"]
            SVC_OCR["OCRExtractorService"]
            SVC_Parser["FieldParserService"]
            SVC_Validator["ValidatorService"]
            SVC_Reco["RecommendationEngine"]
            SVC_Analytics["AnalyticsService"]
        end
        subgraph Workers["Procesamiento Async"]
            BG["BackgroundWorker (ThreadPoolExecutor)"]
            JobTracker["JobTracker (in-DB)"]
        end
    end

    subgraph DB["Base de Datos — PostgreSQL :5432"]
        PG[("PostgreSQL\nsicapa_db")]
    end

    subgraph Storage["Almacenamiento Local"]
        PDF_Store["/data/pdfs/"]
        Export_Store["/data/exports/"]
    end

    Frontend -->|HTTP REST| API
    API --> Services
    API --> Workers
    Services --> DB
    Workers --> Services
    Workers --> JobTracker
    JobTracker --> DB
    SVC_Extract -->|Lee| PDF_Store
    SVC_OCR -->|Lee| PDF_Store
    Frontend -->|Sube archivos| API
    API -->|Guarda| PDF_Store
```

### 3.2 Stack Tecnológico

| Capa | Tecnología | Versión |
|---|---|---|
| Backend | Python + FastAPI | 3.12 / 0.115+ |
| ORM | SQLAlchemy | 2.0+ |
| Migraciones | Alembic | 1.13+ |
| Base de datos | PostgreSQL | 16 |
| Frontend | Streamlit | 1.40+ |
| PDF digital | pdfplumber | 0.11+ |
| PDF escaneado | PaddleOCR | 2.8+ |
| Análisis | Pandas + NumPy | 2.2+ |
| Visualización | Plotly | 5.x |
| Contenedores | Docker + Compose | 2.x |

---

## 4. Modelo de Datos

### 4.1 Diagrama Entidad-Relación

```mermaid
erDiagram
    Student {
        UUID id PK
        string document_type
        string document_number UK
        string full_name
        string gender
        string municipality
        string department
        string school
        string school_calendar
        string school_nature
        timestamp created_at
    }

    ICFESResult {
        UUID id PK
        UUID student_id FK
        string snp UK
        date test_date
        float global_score
        float mathematics
        float reading_critical
        float social_citizens
        float natural_sciences
        float english
        json raw_data
        string extraction_method
        string extraction_status
        string pdf_filename
        timestamp created_at
    }

    Program {
        UUID id PK
        string code UK
        string name
        string faculty
        boolean active
    }

    Admission {
        UUID id PK
        UUID student_id FK
        UUID program_id FK
        string cohort
        date admission_date
        string status
        timestamp created_at
    }

    Recommendation {
        UUID id PK
        UUID student_id FK
        string recommendation_type
        string priority
        string reason
        string cohort
        boolean active
        timestamp generated_at
    }

    PDFProcessingLog {
        UUID id PK
        string filename
        string file_hash
        string status
        string error_message
        UUID student_id FK
        string extraction_method
        integer processing_time_ms
        timestamp processed_at
    }

    Student ||--o{ ICFESResult : "tiene"
    Student ||--o{ Admission : "pertenece a"
    Student ||--o{ Recommendation : "recibe"
    Student ||--o{ PDFProcessingLog : "referenciado por"
    Program ||--o{ Admission : "agrupa"
```

### 4.2 Definición de Campos Clave

#### Student
| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| document_type | VARCHAR(10) | NOT NULL | CC, TI, CE, PA, PPT, PEP |
| document_number | VARCHAR(20) | UNIQUE NOT NULL | Identificador principal |
| full_name | VARCHAR(200) | NOT NULL | Nombre completo como aparece en PDF |
| municipality | VARCHAR(100) | NULLABLE | Municipio (extraído del PDF) |
| department | VARCHAR(100) | NULLABLE | Departamento (extraído del PDF) |
| dane_code | VARCHAR(20) | NULLABLE | Código DANE del colegio |
| school | VARCHAR(300) | NULLABLE | Nombre del colegio |

#### ICFESResult
| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| snp | VARCHAR(20) | UNIQUE NOT NULL | Número de registro ICFES (ej: AC202536138812) |
| exam_date | DATE | NULLABLE | Fecha de aplicación del examen |
| global_score | INTEGER | NOT NULL | Puntaje global ponderado (0–500) |
| global_percentile | INTEGER | NULLABLE | Percentil nacional (0–100) |
| mathematics | FLOAT | NOT NULL | Puntaje Matemáticas (0–100) |
| mathematics_percentile | INTEGER | NULLABLE | Percentil Matemáticas |
| reading_critical | FLOAT | NOT NULL | Puntaje Lectura Crítica (0–100) |
| reading_percentile | INTEGER | NULLABLE | Percentil Lectura Crítica |
| social_citizens | FLOAT | NOT NULL | Puntaje Sociales y Ciudadanas (0–100) |
| social_percentile | INTEGER | NULLABLE | Percentil Sociales |
| natural_sciences | FLOAT | NOT NULL | Puntaje Ciencias Naturales (0–100) |
| science_percentile | INTEGER | NULLABLE | Percentil Ciencias Naturales |
| english | FLOAT | NOT NULL | Puntaje Inglés (0–100) |
| english_percentile | INTEGER | NULLABLE | Percentil Inglés |
| english_level | VARCHAR(5) | NULLABLE | Nivel MCER: A-, A1, A2, B1, B+ |
| score_consistency_ok | BOOLEAN | NOT NULL | True si global extraído ≈ global calculado |
| extraction_status | VARCHAR(20) | NOT NULL | PROCESSED, PENDING_REVIEW, FAILED, REJECTED |
| extraction_method | VARCHAR(10) | NOT NULL | DIGITAL, OCR |
| pdf_format | VARCHAR(10) | NOT NULL | FORMAT_B (único aceptado) |
| raw_data | JSONB | NULLABLE | Texto crudo extraído para debug |

#### PDFProcessingLog — Estados
| Estado | Significado |
|---|---|
| `QUEUED` | En cola de procesamiento |
| `PROCESSING` | En proceso actualmente |
| `SUCCESS` | Extraído y guardado correctamente |
| `PENDING_REVIEW` | Extraído parcialmente, requiere revisión manual |
| `FAILED` | Error irrecuperable, no se pudo extraer |
| `DUPLICATE` | Hash idéntico a un PDF ya procesado |

---

## 5. Pipeline de Extracción PDF

### 5.1 Flujo Principal

```mermaid
flowchart TD
    A([PDF recibido]) --> B{Validar archivo\nes PDF válido?}
    B -->|no| ERR1([Rechazar: no es PDF])
    B -->|sí| C{¿Hash SHA-256\nduplica do?}
    C -->|sí| ERR2([Status: DUPLICATE\nno reprocesar])
    C -->|no| D[Guardar en /data/pdfs/]
    D --> E[pdfplumber: extraer texto\nde todas las páginas]
    E --> F{¿Chars extraídos\n≥ 50?}
    F -->|no| G[Convertir PDF a imagen\nPaddleOCR]
    G --> H[Texto OCR]
    F -->|sí| H
    H --> I{detect_format\ntexto}
    I -->|FORMAT_A| REJ([Status: REJECTED\nmensaje instructivo])
    I -->|FORMAT_B| J[ParserFormatB]
    I -->|FORMAT_C| K[ParserFormatC]
    I -->|UNKNOWN| L[ParserGeneric\npatrones universales]
    J --> M{Campos obligatorios\ncompletos?}
    K --> M
    L --> M
    M -->|no| PEND([Status: PENDING_REVIEW\n→ revisión manual])
    M -->|sí| N{Validar rangos\n0-100 / 0-500}
    N -->|fuera de rango| PEND
    N -->|OK| O{Verificar consistencia\nglobal ≈ fórmula ICFES}
    O -->|diferencia > 2| PEND
    O -->|OK| P[Upsert Student\n+ ICFESResult]
    P --> Q[Generar Recommendations]
    Q --> R([Status: PROCESSED ✅])
```

### 5.2 Flujo de Revisión Manual (PENDING_REVIEW)

Para PDFs con formato desconocido o extracción parcial, el coordinador accede al dashboard y completa los campos faltantes manualmente:

```mermaid
flowchart LR
    A([PDF en PENDING_REVIEW]) --> B[Dashboard muestra\nformulario pre-llenado\ncon campos extraídos]
    B --> C[Coordinador corrige\nlos campos faltantes]
    C --> D[PUT /students/id/icfes\ncon datos corregidos]
    D --> E[Re-validar consistencia]
    E --> F([Status: PROCESSED\nextraction_method = MANUAL])
```

> Cuando varios PDFs del mismo formato desconocido llegan a PENDING_REVIEW: extraer uno manualmente, documentar el patrón en `docs/pdf_formats/format_D_YYYY.md`, crear `ParserFormatD` y re-procesar el lote.

### 5.2 Estrategia de Parsers — Formatos Conocidos

Se implementa un **Strategy Pattern** con tres formatos identificados mediante análisis de PDFs reales:

```
FieldParserService
    ├── detect_format(text) → "FORMAT_A" | "FORMAT_B" | "FORMAT_C" | "UNKNOWN"
    │
    ├── FORMAT_A → RECHAZAR inmediatamente (web screenshot, datos incompletos)
    │   Señal: "Reporte general" + "Imprimir PDF" sin "Datos del evaluado"
    │
    ├── FORMAT_B → ParserFormatB (2020 en adelante)
    │   Señal: "Datos del evaluado" + "Número de registro:" en línea separada
    │   Datos en: p.2 (personales + global + LC), p.3 (Mat), p.4 (Soc+Cien), p.5 (Ing)
    │   Nombre: "Nombre Completo:" → nombres primero
    │   Fecha: DD/MM/YYYY
    │   Ver: docs/pdf_formats/format_B_2025.md
    │
    ├── FORMAT_C → ParserFormatC (pre-2020)
    │   Señal: "REPORTE DE RESULTADOS" + "INDIVIDUAL" en mayúsculas
    │   Datos en: p.1 completa (todo), p.2 (niveles de desempeño)
    │   Nombre: "Apellidos y nombres:" → APELLIDOS primero
    │   Fecha: "DD DE MES DE YYYY" (texto en español)
    │   Sin municipio/departamento/colegio/DANE
    │   Ver: docs/pdf_formats/format_C_pre2020.md
    │
    ├── UNKNOWN → ParserGeneric (intento de extracción por patrones universales)
    │   Patrones universales válidos en TODOS los formatos conocidos:
    │   - SNP:        r"AC\d{12,15}"
    │   - Documento:  r"(CC|TI|CE|PA|PPT|PEP|C\.C\.|T\.I\.)\s+(\d{6,12})"
    │   - Global:     número 0-500 cercano a "global" o "500 puntos"
    │   - Áreas:      número 0-100 cercano a nombre de área (LC, Mat, Soc, Cien, Ing)
    │   Si consistencia global ≈ fórmula → status = PROCESSED con pdf_format = "UNKNOWN"
    │   Si consistencia falla o faltan campos → status = PENDING_REVIEW
    │
    └── PENDING_REVIEW → flujo de corrección manual en el dashboard
```

> Al descubrir un nuevo formato frecuente: documentar en `docs/pdf_formats/`, crear `ParserFormatD`, agregar tests. El GenericParser actúa como red de seguridad hasta entonces. Ver `docs/pdf_formats/README.md`.

### 5.3 Campos a Extraer

| Campo | Obligatorio | Fuente en PDF |
|---|---|---|
| Nombre completo | Sí | Cabecera del reporte |
| Tipo documento | Sí | Cabecera |
| Número documento | Sí | Cabecera |
| SNP | Sí | Número de reporte |
| Fecha presentación | No | Datos generales |
| Puntaje global | Sí | Resumen de resultados |
| Matemáticas | Sí | Tabla de áreas |
| Lectura Crítica | Sí | Tabla de áreas |
| Sociales y Ciudadanas | Sí | Tabla de áreas |
| Ciencias Naturales | Sí | Tabla de áreas |
| Inglés | Sí | Tabla de áreas |
| Género | No | Datos personales |
| Municipio | No | Datos personales |
| Departamento | No | Datos personales |
| Colegio | No | Datos personales |
| Calendario | No | Datos del colegio |
| Naturaleza | No | Datos del colegio |

---

## 6. Contratos de API

Base URL: `http://localhost:8000/api/v1`

### 6.1 Carga de PDFs

#### `POST /upload/single`
Carga y procesa un PDF individual.

**Request:** `multipart/form-data`
```
file: <PDF file>
program_code: string (IDIA | ITG | IE)
cohort: string (e.g. "2024-2")
```

**Response 202 Accepted:**
```json
{
  "job_id": "uuid",
  "status": "QUEUED",
  "filename": "resultado_123456.pdf"
}
```

#### `POST /upload/batch`
Carga múltiples PDFs en una operación.

**Request:** `multipart/form-data`
```
files: <lista de PDFs>
program_code: string
cohort: string
```

**Response 202 Accepted:**
```json
{
  "job_id": "uuid",
  "total_files": 3000,
  "status": "QUEUED"
}
```

#### `GET /upload/job/{job_id}`
Consulta el estado de un job de procesamiento.

**Response 200:**
```json
{
  "job_id": "uuid",
  "status": "PROCESSING",
  "total": 3000,
  "processed": 1240,
  "success": 1198,
  "pending_review": 30,
  "failed": 12,
  "percent_complete": 41.3,
  "estimated_seconds_remaining": 320
}
```

---

### 6.2 Estudiantes

#### `GET /students/`
**Query params:** `program_code`, `cohort`, `risk_level` (low|medium|high), `search` (nombre/documento), `page`, `page_size`

**Response 200:**
```json
{
  "total": 2987,
  "page": 1,
  "page_size": 50,
  "items": [
    {
      "id": "uuid",
      "document_number": "1002345678",
      "full_name": "GARCIA PEREZ ANDRES",
      "municipality": "Santa Marta",
      "program": "IDIA",
      "cohort": "2024-2",
      "global_score": 287,
      "risk_level": "medium",
      "recommendations_count": 2
    }
  ]
}
```

#### `GET /students/{id}`
Detalle completo de un estudiante.

**Response 200:**
```json
{
  "id": "uuid",
  "document_type": "CC",
  "document_number": "1002345678",
  "full_name": "GARCIA PEREZ ANDRES",
  "gender": "M",
  "municipality": "Santa Marta",
  "department": "Magdalena",
  "school": "Colegio Departamental Rodrigo de Bastidas",
  "school_calendar": "A",
  "icfes_result": {
    "snp": "AC20241234567",
    "global_score": 287,
    "mathematics": 54,
    "reading_critical": 58,
    "social_citizens": 60,
    "natural_sciences": 62,
    "english": 53,
    "extraction_method": "DIGITAL",
    "extraction_status": "PROCESSED"
  },
  "admission": {
    "program": "IDIA",
    "cohort": "2024-2"
  },
  "recommendations": [
    {
      "type": "NIVELACION_MATEMATICAS",
      "priority": "HIGH",
      "reason": "Matemáticas 54 < umbral"
    }
  ]
}
```

#### `PUT /students/{id}/icfes`
Corrección manual de resultados (para casos PENDING_REVIEW).

**Request body:**
```json
{
  "global_score": 287,
  "mathematics": 54,
  "reading_critical": 58,
  "social_citizens": 60,
  "natural_sciences": 62,
  "english": 53
}
```

---

### 6.3 Analytics

#### `GET /analytics/summary`
**Query params:** `cohort`, `program_code`

**Response 200:**
```json
{
  "cohort": "2024-2",
  "total_students": 2987,
  "processed": 2945,
  "pending_review": 32,
  "avg_global": 283.4,
  "avg_mathematics": 53.2,
  "avg_reading": 57.8,
  "avg_social": 60.1,
  "avg_sciences": 58.9,
  "avg_english": 52.1,
  "risk_distribution": {
    "low": 892,
    "medium": 1403,
    "high": 650
  },
  "recommendations_summary": {
    "NIVELACION_MATEMATICAS": 1640,
    "NIVELACION_LECTURA": 890,
    "NIVELACION_INGLES": 1820
  }
}
```

#### `GET /analytics/by-program`
Breakdown por programa académico. Misma estructura que summary pero agrupado.

#### `GET /analytics/territorial`
```json
{
  "by_department": [
    {"department": "Magdalena", "count": 1823, "avg_global": 278.3},
    {"department": "Cesar", "count": 654, "avg_global": 291.1}
  ],
  "by_municipality": [...]
}
```

#### `GET /analytics/pending-review`
Lista de PDFs con `extraction_status = PENDING_REVIEW` para revisión manual.

---

### 6.4 Programas y Admisiones

#### `GET /programs/`
Lista los programas activos.

#### `POST /programs/`
Crear nuevo programa.

**Request body:**
```json
{
  "code": "IDIA",
  "name": "Ingeniería de Datos e Inteligencia Artificial",
  "faculty": "Facultad de Ingeniería y Ciencias del Agua"
}
```

#### `GET /admissions/`
**Query params:** `cohort`, `program_code`, `page`, `page_size`

---

### 6.5 Logs de Procesamiento

#### `GET /processing-logs/`
**Query params:** `status`, `cohort`, `date_from`, `date_to`

```json
{
  "items": [
    {
      "id": "uuid",
      "filename": "AC20241234567.pdf",
      "status": "PENDING_REVIEW",
      "error_message": "Campo 'english' no encontrado",
      "extraction_method": "DIGITAL",
      "processing_time_ms": 340,
      "processed_at": "2026-06-17T10:32:11Z"
    }
  ]
}
```

---

## 7. Estructura de Carpetas del Proyecto

```
sicapa/
│
├── CLAUDE.md                       ← Instrucciones para Claude Code
├── AGENTS.md                       ← Agentes de desarrollo Claude Code
├── SICAPA.md                       ← Project Brief original
│
├── docs/
│   ├── specs.md                    ← Este documento
│   ├── pdf_formats/                ← Documentar formato PDF por año (Sprint 2)
│   │   ├── README.md
│   │   ├── format_v2022.md
│   │   └── format_v2024.md
│   └── adr/                        ← Architecture Decision Records
│       └── 001-ocr-strategy.md
│
├── docker-compose.yml
├── .env.example
├── .gitignore
│
├── backend/
│   ├── pyproject.toml              ← Dependencias (uv o pip)
│   ├── requirements.txt
│   │
│   ├── alembic/
│   │   ├── alembic.ini
│   │   ├── env.py
│   │   └── versions/
│   │       └── 001_initial_schema.py
│   │
│   └── app/
│       ├── main.py                 ← FastAPI app, CORS, routers
│       ├── config.py               ← Pydantic BaseSettings (.env)
│       ├── database.py             ← Engine, SessionLocal, Base
│       │
│       ├── models/                 ← SQLAlchemy ORM (tabla por archivo)
│       │   ├── __init__.py
│       │   ├── student.py
│       │   ├── icfes_result.py
│       │   ├── program.py
│       │   ├── admission.py
│       │   ├── recommendation.py
│       │   └── processing_log.py
│       │
│       ├── schemas/                ← Pydantic v2 (request/response DTOs)
│       │   ├── __init__.py
│       │   ├── student.py
│       │   ├── icfes_result.py
│       │   ├── admission.py
│       │   ├── analytics.py
│       │   ├── upload.py
│       │   └── recommendation.py
│       │
│       ├── api/
│       │   └── v1/
│       │       ├── router.py       ← Agrega todos los sub-routers
│       │       └── endpoints/
│       │           ├── upload.py
│       │           ├── students.py
│       │           ├── analytics.py
│       │           ├── programs.py
│       │           ├── admissions.py
│       │           └── processing_logs.py
│       │
│       ├── services/
│       │   ├── pdf_extractor.py    ← pdfplumber pipeline
│       │   ├── ocr_extractor.py    ← PaddleOCR pipeline
│       │   ├── field_parser.py     ← Strategy pattern: parsers por versión
│       │   ├── validator.py        ← Reglas de negocio y validación
│       │   ├── recommendation_engine.py
│       │   ├── analytics_service.py
│       │   └── batch_processor.py  ← ThreadPoolExecutor + job tracking
│       │
│       ├── repositories/           ← Acceso a datos (patrón Repository)
│       │   ├── student_repository.py
│       │   ├── result_repository.py
│       │   └── log_repository.py
│       │
│       └── utils/
│           ├── file_utils.py       ← Hash, validación tipo MIME
│           └── text_utils.py       ← Limpieza de texto OCR
│
├── frontend/
│   ├── app.py                      ← Streamlit entry + navegación
│   │
│   ├── pages/
│   │   ├── 01_📤_Carga.py
│   │   ├── 02_📊_Dashboard.py
│   │   ├── 03_🎓_Por_Programa.py
│   │   ├── 04_🗺️_Territorial.py
│   │   └── 05_⚠️_Nivelacion.py
│   │
│   ├── components/
│   │   ├── kpi_cards.py            ← Tarjetas de indicadores
│   │   ├── charts.py               ← Funciones Plotly reutilizables
│   │   ├── tables.py               ← DataFrames con filtros
│   │   └── upload_widget.py        ← Componente de carga con progreso
│   │
│   └── utils/
│       └── api_client.py           ← Wrapper requests → FastAPI
│
└── data/
    ├── pdfs/                       ← PDFs subidos (en .gitignore)
    ├── samples/                    ← PDFs de prueba anonimizados
    └── exports/                    ← Reportes CSV/Excel generados
```

---

## 8. Reglas de Negocio (implementadas en ValidatorService)

### RN-01: Detección de formato y rechazo de Formato A
Antes de cualquier extracción, clasificar el PDF:
- Contiene `"REPORTE DE RESULTADOS"` + `"INDIVIDUAL"` → **Formato C** (pre-2020) → procesar.
- Contiene `"Datos del evaluado"` + `"Número de registro:"` → **Formato B** (2020+) → procesar.
- Contiene `"Reporte general"` + `"Imprimir PDF"` sin `"Datos del evaluado"` → **Formato A** → `status = REJECTED`.
  - Mensaje al coordinador: *"PDF incompleto (captura web). Pida al estudiante descargar desde icfes.gov.co → Resultados → Individuales."*
- Ninguno de los anteriores → `status = PENDING_REVIEW` con nota `"Formato desconocido"`.

### RN-02: PDF sin texto suficiente
Si `pdfplumber` extrae menos de 50 caracteres en la página 2 → activar pipeline OCR.

### RN-03: Campos obligatorios
Si faltan `document_number`, `snp`, `global_score` o cualquiera de los 5 puntajes → `status = PENDING_REVIEW` con lista de campos faltantes.

### RN-04: Rangos válidos
- Cada área: 0 ≤ score ≤ 100
- Global: 0 ≤ global_score ≤ 500
- Fuera de rango → `PENDING_REVIEW` con mensaje descriptivo.

### RN-05: Validación de consistencia del puntaje global
El ICFES usa fórmula conocida:
```
global_calculado = round(((LC*3 + Mat*3 + Soc*3 + Cien*3 + Ing*1) / 13) * 5)
```
- Si `|global_extraido - global_calculado| ≤ 2` → `score_consistency_ok = True`
- Si `|global_extraido - global_calculado| > 2` → `score_consistency_ok = False`, `status = PENDING_REVIEW`
  - Razón: posible error de OCR o extracción incorrecta de un puntaje.

### RN-06: Deduplicación
- Si el hash SHA-256 del archivo ya existe → `status = DUPLICATE`, no reprocesar.
- Si el `snp` ya existe en BD → upsert (actualizar), no duplicar.
- Si el `document_number` ya existe con distinto `snp` → agregar nuevo ICFESResult (historial por año).

### RN-07: Nivel de riesgo (calculado en consulta, nunca almacenado)
| Riesgo | Condición |
|---|---|
| `low` | global_score ≥ 300 |
| `medium` | 250 ≤ global_score < 300 |
| `high` | global_score < 250 |

### RN-08: Normalización del tipo de documento
Normalizar antes de almacenar: eliminar puntos, strip, upper.
`"P.P.T."` → `"PPT"` | `"C.C."` → `"CC"` | `"T.I."` → `"TI"`
Tipos válidos: `CC`, `TI`, `CE`, `PA`, `PPT`, `PEP`. Otros → `PENDING_REVIEW`.

> Nota: Los umbrales de recomendación de nivelación por área (Sprint 5) se configuran en `.env`, no se hardcodean.

---

## 9. Configuración del Entorno

### Variables de entorno (`.env`)
```env
# Base de datos
DATABASE_URL=postgresql://sicapa:sicapa123@localhost:5432/sicapa_db

# Rutas
PDF_STORAGE_PATH=./data/pdfs
SAMPLE_PATH=./data/samples

# Procesamiento
MAX_WORKERS=4
PDF_TEXT_MIN_CHARS=50
BATCH_CHUNK_SIZE=50

# API
API_HOST=0.0.0.0
API_PORT=8000
CORS_ORIGINS=http://localhost:8501
```

### Docker Compose
```yaml
# Servicios definidos:
# - postgres:16-alpine   → :5432
# - backend (FastAPI)    → :8000
# - frontend (Streamlit) → :8501
```

---

## 10. Criterios de Aceptación por Sprint

### Sprint 1 — Infraestructura y Base de Datos
- [ ] Docker Compose levanta los 3 servicios sin errores
- [ ] Migraciones Alembic crean todas las tablas correctamente
- [ ] Seed de 3 programas insertado
- [ ] Endpoints CRUD de programas y admisiones funcionando
- [ ] Health check `GET /health` responde `{"status": "ok"}`

### Sprint 2 — Extractor Formato B (PDF oficial 2020+)
Alcance: únicamente `ParserFormatB`. Es el formato de los admitidos más recientes y el prioritario.
- [ ] `detect_format()` distingue correctamente Formato A / B / otro
- [ ] Formato A es rechazado con mensaje instructivo
- [ ] `POST /upload/single` procesa `PDF_RESULTADOS_AC*.pdf` correctamente
- [ ] Extrae los 14 campos de Formato B con ≥ 95% de precisión
- [ ] Verificación de consistencia del global funciona
- [ ] PDFs no-B quedan en `PENDING_REVIEW` con mensaje `"Formato no soportado aún"`
- [ ] Deduplicación por hash SHA-256 funciona
- [ ] `POST /upload/batch` procesa lote de 50 PDFs sin errores

### Sprint 3 — Extractor Formato C (PDF oficial pre-2020)
Alcance: `ParserFormatC` para reportes anteriores a 2020.
- [ ] `detect_format()` identifica Formato C correctamente
- [ ] Extrae campos disponibles de Formato C (sin municipio/colegio — esos van `NULL`)
- [ ] Fecha en formato `"DD DE MES DE YYYY"` se parsea correctamente
- [ ] Nombre en orden "Apellidos primero" se almacena como viene, sin invertir
- [ ] Verificación de consistencia del global funciona igual que en Formato B
- [ ] Tests con PDF `AC201910879593_1.pdf` de muestra pasan

### Sprint 4 — OCR para PDFs Escaneados
Alcance: PaddleOCR como fallback cuando pdfplumber no extrae texto.
- [ ] Pipeline OCR activa cuando texto extraído < 50 caracteres
- [ ] OCR funciona sobre Formato B y C escaneados
- [ ] Precisión ≥ 85% sobre muestra de PDFs escaneados
- [ ] Tiempo de procesamiento por PDF ≤ 30 segundos

### Sprint 5 — Dashboard Streamlit
- [ ] Las 5 páginas cargan datos reales desde la API
- [ ] Dashboard general muestra KPIs actualizados
- [ ] Formulario de revisión manual para PDFs en `PENDING_REVIEW`
- [ ] Carga batch de 100 PDFs de prueba sin errores

### Sprint 6 — Motor de Recomendaciones
- [ ] Recomendaciones generadas automáticamente al procesar cada PDF
- [ ] Umbrales configurables desde `.env`
- [ ] Vista de nivelación en dashboard muestra estudiantes en riesgo

### Sprints Futuros (no MVP)
- **Parser Genérico**: extracción por patrones universales para formatos desconocidos
- **Formatos adicionales**: a medida que aparezcan, documentar en `docs/pdf_formats/` y agregar parser
- **Modelos predictivos ML**: Decision Tree, Random Forest, XGBoost

---

## 11. Decisiones Arquitectónicas Registradas

### ADR-001: pdfplumber como método primario
**Decisión:** Intentar primero extracción de texto digital antes de OCR.
**Razón:** Los PDFs del ICFES modernos son digitales. OCR es 10x más lento y tiene mayor tasa de error.
**Consecuencia:** El 80–90% de PDFs se procesarán rápidamente; OCR solo para casos edge.

### ADR-002: ThreadPoolExecutor en lugar de Celery
**Decisión:** Procesamiento batch con `concurrent.futures.ThreadPoolExecutor`.
**Razón:** Sistema local de un solo usuario. Celery + Redis agrega complejidad innecesaria para 3000 archivos procesados dos veces al año.
**Consecuencia:** No hay reintentos automáticos persistentes entre reinicios. Aceptable para el caso de uso.

### ADR-003: Strategy Pattern para parsers de PDF
**Decisión:** Un parser por versión de formato PDF.
**Razón:** El formato del ICFES cambia anualmente. Un parser monolítico se volvería inmanejable.
**Consecuencia:** Al recibir PDFs de un nuevo año, solo se agrega un nuevo parser sin tocar los existentes.

### ADR-004: risk_level calculado en tiempo de consulta
**Decisión:** `risk_level` no se almacena en BD, se calcula desde `global_score`.
**Razón:** Los umbrales pueden cambiar por decisión institucional. Recalcular es instantáneo.
**Consecuencia:** Si los umbrales cambian, todos los registros históricos se recategorizan automáticamente.
