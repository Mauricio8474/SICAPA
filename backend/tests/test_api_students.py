"""
API integration tests for /api/v1/students endpoints.

Uses a real SQLite DB (via the `db` fixture) so the SQL queries in the
endpoint are exercised, not just mocked.
"""
import uuid

import pytest


# ── helpers ───────────────────────────────────────────────────────────────────

def _make_student(db, doc_num="1001234567", name="JUAN PÉREZ", doc_type="CC"):
    from app.models.student import Student
    s = Student(document_type=doc_type, document_number=doc_num, full_name=name)
    db.add(s)
    db.flush()
    return s


def _make_icfes(db, student_id, snp="AC202536138812", global_score=290):
    from app.models.icfes_result import ICFESResult
    r = ICFESResult(
        student_id=student_id,
        snp=snp,
        global_score=global_score,
        mathematics=55.0,
        reading_critical=52.0,
        social_citizens=53.0,
        natural_sciences=51.0,
        english=48.0,
        extraction_status="PROCESSED",
        extraction_method="DIGITAL",
        pdf_format="FORMAT_B",
        score_consistency_ok=True,
    )
    db.add(r)
    db.flush()
    return r


# ── GET /students/ ─────────────────────────────────────────────────────────────

def test_list_students_empty_db(client):
    """Empty database → total=0 and empty items list."""
    response = client.get("/api/v1/students/")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 0
    assert body["items"] == []


def test_list_students_returns_existing_student(client, db):
    """A student with an ICFES result appears in the list with correct fields."""
    s = _make_student(db, doc_num="5551112223", name="ANA GÓMEZ")
    _make_icfes(db, s.id, snp="AC202500000099", global_score=320)
    db.commit()

    response = client.get("/api/v1/students/")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    item = body["items"][0]
    assert item["full_name"] == "ANA GÓMEZ"
    assert item["document_number"] == "5551112223"
    assert item["global_score"] == 320


def test_list_students_search_by_name(client, db):
    """Search filter returns only matching students."""
    s1 = _make_student(db, doc_num="AAA001", name="CARLOS PÉREZ")
    s2 = _make_student(db, doc_num="AAA002", name="DIANA TORRES")
    _make_icfes(db, s1.id, snp="AC000000001", global_score=300)
    _make_icfes(db, s2.id, snp="AC000000002", global_score=310)
    db.commit()

    response = client.get("/api/v1/students/?search=CARLOS")
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 1
    assert items[0]["full_name"] == "CARLOS PÉREZ"


def test_list_students_pagination(client, db):
    """page_size parameter limits the number of returned items."""
    for i in range(5):
        s = _make_student(db, doc_num=f"PAG{i:03d}", name=f"ESTUDIANTE {i}")
        _make_icfes(db, s.id, snp=f"AC{i:018d}", global_score=300 + i)
    db.commit()

    response = client.get("/api/v1/students/?page_size=3")
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 3
    assert body["total"] == 5


# ── GET /students/{id} ────────────────────────────────────────────────────────

def test_get_student_not_found_returns_404(client):
    response = client.get(f"/api/v1/students/{uuid.uuid4()}")
    assert response.status_code == 404


def test_get_student_returns_full_detail(client, db):
    """GET /{id} returns student details including ICFES result."""
    s = _make_student(db, doc_num="9998887776", name="LUISA MARTÍNEZ")
    _make_icfes(db, s.id, snp="AC202500009999", global_score=350)
    db.commit()

    response = client.get(f"/api/v1/students/{s.id}")
    assert response.status_code == 200
    body = response.json()
    assert body["full_name"] == "LUISA MARTÍNEZ"
    assert body["icfes_result"]["global_score"] == 350
    assert body["icfes_result"]["snp"] == "AC202500009999"
    assert "recommendations" in body


def test_get_student_includes_active_recommendations(client, db):
    """Active recommendations appear in the student detail; inactive ones are excluded."""
    from app.models.recommendation import Recommendation

    s = _make_student(db, doc_num="7776665554", name="PEDRO RAMOS")
    _make_icfes(db, s.id, snp="AC202500008888", global_score=240)
    db.add(Recommendation(student_id=s.id, recommendation_type="RIESGO_ACADEMICO",
                           priority="HIGH", reason="global < 250", active=True))
    db.add(Recommendation(student_id=s.id, recommendation_type="NIVELACION_INGLES",
                           priority="MEDIUM", reason="old rec", active=False))
    db.commit()

    response = client.get(f"/api/v1/students/{s.id}")
    assert response.status_code == 200
    recos = response.json()["recommendations"]
    assert len(recos) == 1
    assert recos[0]["recommendation_type"] == "RIESGO_ACADEMICO"


# ── PUT /students/{id}/icfes ──────────────────────────────────────────────────

def test_manual_update_not_found_returns_404(client):
    payload = dict(
        global_score=300, mathematics=60.0, reading_critical=60.0,
        social_citizens=60.0, natural_sciences=60.0, english=60.0,
    )
    response = client.put(f"/api/v1/students/{uuid.uuid4()}/icfes", json=payload)
    assert response.status_code == 404


def test_manual_update_persists_new_scores(client, db):
    """PUT /students/{id}/icfes updates scores and marks extraction as MANUAL."""
    s = _make_student(db, doc_num="3334445556", name="SOFÍA VARGAS")
    _make_icfes(db, s.id, snp="AC202500001111", global_score=200)
    db.commit()

    payload = dict(
        global_score=320,
        mathematics=65.0,
        reading_critical=63.0,
        social_citizens=61.0,
        natural_sciences=64.0,
        english=67.0,
    )
    response = client.put(f"/api/v1/students/{s.id}/icfes", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["global_score"] == 320
    assert body["mathematics"] == 65.0
    assert body["extraction_method"] == "MANUAL"


def test_manual_update_validates_score_range(client, db):
    """Scores outside valid range [0-100] or global outside [0-500] are rejected."""
    s = _make_student(db, doc_num="1112223334", name="TEST RANGE")
    _make_icfes(db, s.id, snp="AC202500002222", global_score=200)
    db.commit()

    payload = dict(
        global_score=999,          # > 500 → invalid
        mathematics=60.0,
        reading_critical=60.0,
        social_citizens=60.0,
        natural_sciences=60.0,
        english=60.0,
    )
    response = client.put(f"/api/v1/students/{s.id}/icfes", json=payload)
    assert response.status_code == 422
