"""
Shared pytest fixtures for SICAPA backend tests.

DB strategy: each test gets a fresh in-memory SQLite database so tests are
fully isolated without requiring a running PostgreSQL instance.

SQLite compatibility notes:
- UUID(as_uuid=True) from postgresql dialect → rendered as CHAR(32) by SQLAlchemy ✓
- JSONB from postgresql dialect → patched below to render as TEXT ✓
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

# ── SQLite compatibility: register JSONB as TEXT ────────────────────────────
# Must happen before any engine/table creation.
from sqlalchemy.dialects.sqlite.base import SQLiteTypeCompiler  # noqa: E402

if not hasattr(SQLiteTypeCompiler, "visit_JSONB"):
    SQLiteTypeCompiler.visit_JSONB = lambda self, type_, **kw: "TEXT"


# ── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def _no_seed(monkeypatch):
    """Prevent lifespan's _seed_programs() from using the PostgreSQL connection."""
    monkeypatch.setattr("app.main._seed_programs", lambda: None)


@pytest.fixture
def db():
    """Fresh in-memory SQLite session — each test gets a clean, isolated database."""
    from app.database import Base
    import app.models.student          # noqa: F401
    import app.models.icfes_result     # noqa: F401
    import app.models.admission        # noqa: F401
    import app.models.program          # noqa: F401
    import app.models.recommendation   # noqa: F401
    import app.models.processing_log   # noqa: F401

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = Session()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture
def client(db):
    """FastAPI TestClient with the isolated SQLite session injected via dependency override."""
    from app.main import app
    from app.database import get_db

    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
