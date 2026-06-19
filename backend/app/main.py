from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import SessionLocal
from app.api.v1.router import router


PROGRAMS_SEED = [
    {"code": "IDIA", "name": "Ingeniería de Datos e Inteligencia Artificial", "faculty": "Facultad de Ingeniería y Ciencias del Agua"},
    {"code": "ITG",  "name": "Ingeniería Topográfica y Geomática",            "faculty": "Facultad de Ingeniería y Ciencias del Agua"},
    {"code": "IE",   "name": "Ingeniería Eléctrica",                          "faculty": "Facultad de Ingeniería y Ciencias del Agua"},
]


def _seed_programs():
    from app.models.program import Program
    db = SessionLocal()
    try:
        for data in PROGRAMS_SEED:
            exists = db.query(Program).filter(Program.code == data["code"]).first()
            if not exists:
                db.add(Program(**data))
        db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    _seed_programs()
    yield


app = FastAPI(
    title="SICAPA API",
    description="Sistema Inteligente de Caracterización y Analítica Predictiva de Admitidos",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok", "version": "1.0.0"}
