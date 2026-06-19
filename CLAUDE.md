# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Proyecto

**SICAPA** — Sistema Inteligente de Caracterización y Analítica Predictiva de Admitidos  
Institución Universitaria de Santa Marta. Extrae resultados Saber 11 de PDFs del ICFES,
los almacena en PostgreSQL y genera dashboards de caracterización académica.

Lee `docs/specs.md` para la arquitectura completa y `AGENTS.md` para las instrucciones por agente.

## Comandos

```bash
# Levantar todos los servicios
docker compose up --build

# Solo base de datos (desarrollo local)
docker compose up postgres -d

# Backend en modo desarrollo (desde /backend)
cd backend && uvicorn app.main:app --reload --port 8000

# Aplicar migraciones
cd backend && alembic upgrade head

# Nueva migración
cd backend && alembic revision --autogenerate -m "descripcion"

# Tests
cd backend && pytest tests/ -v --tb=short

# Frontend en modo desarrollo (desde /frontend)
cd frontend && streamlit run app.py
```

## Arquitectura

- `backend/app/models/` — SQLAlchemy ORM (una entidad por archivo)
- `backend/app/schemas/` — Pydantic v2 DTOs (separar Request de Response)
- `backend/app/api/v1/endpoints/` — FastAPI routers (sin lógica de negocio)
- `backend/app/services/` — Lógica de negocio (Sprint 2+)
- `backend/alembic/versions/` — Migraciones de BD
- `frontend/pages/` — Páginas Streamlit numeradas
- `data/pdfs/` — PDFs subidos (en .gitignore)

## Formatos PDF soportados

| Formato | Período | Estado |
|---|---|---|
| B (`PDF_RESULTADOS_AC*.pdf`) | 2020+ | ✅ Sprint 2 |
| C (`AC*_1.pdf`) | Pre-2020 | ✅ Sprint 3 |
| A (web screenshot) | Cualquiera | ❌ Siempre rechazado |

Ver `docs/pdf_formats/` para patrones regex exactos.

## Reglas críticas

- **Sin APIs de IA externas** — ni OpenAI, ni Anthropic API, ni Gemini
- `risk_level` nunca se almacena en BD — se calcula desde `global_score` en consulta
- Los umbrales de nivelación se leen de `config.py` / `.env`, nunca hardcodeados
- Los endpoints no contienen lógica de negocio — delegar a `services/`
- `data/pdfs/` y `.env` nunca van al repositorio git
