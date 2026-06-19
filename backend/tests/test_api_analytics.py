"""
API integration tests for /api/v1/analytics endpoints.

Uses a real SQLite DB with seed data to validate the SQL aggregations, filters,
and the nivelacion/threshold endpoints that were added in Sprint 5.
"""
import pytest


# ── helpers ───────────────────────────────────────────────────────────────────

def _make_student(db, doc_num, name="TEST"):
    from app.models.student import Student
    s = Student(document_type="CC", document_number=doc_num, full_name=name)
    db.add(s)
    db.flush()
    return s


def _make_icfes(db, student_id, snp, global_score=300,
                mathematics=60.0, reading_critical=60.0, english=60.0,
                status="PROCESSED"):
    from app.models.icfes_result import ICFESResult
    r = ICFESResult(
        student_id=student_id, snp=snp,
        global_score=global_score,
        mathematics=mathematics,
        reading_critical=reading_critical,
        social_citizens=60.0,
        natural_sciences=60.0,
        english=english,
        extraction_status=status,
        extraction_method="DIGITAL",
        pdf_format="FORMAT_B",
        score_consistency_ok=True,
    )
    db.add(r)
    db.flush()
    return r


# ── GET /analytics/thresholds ─────────────────────────────────────────────────

def test_get_thresholds_returns_config_values(client):
    """Thresholds endpoint exposes the values from settings (defaults in tests)."""
    response = client.get("/api/v1/analytics/thresholds")
    assert response.status_code == 200
    body = response.json()
    assert body["threshold_mathematics"] == 50.0
    assert body["threshold_reading"] == 50.0
    assert body["threshold_english"] == 50.0
    assert body["risk_low"] == 300
    assert body["risk_medium"] == 250


# ── GET /analytics/summary ────────────────────────────────────────────────────

def test_get_summary_empty_db_returns_zeros(client):
    """Summary on an empty database returns zeros and no errors."""
    response = client.get("/api/v1/analytics/summary")
    assert response.status_code == 200
    body = response.json()
    assert body["total_processed"] == 0
    assert body["avg_global"] is None
    assert body["risk_distribution"]["high"] == 0


def test_get_summary_counts_all_icfes_records(client, db):
    """Summary counts ALL ICFESResult records (endpoint has no status filter)."""
    s1 = _make_student(db, "S001")
    s2 = _make_student(db, "S002")
    s3 = _make_student(db, "S003")
    _make_icfes(db, s1.id, "SNP001", global_score=400, status="PROCESSED")
    _make_icfes(db, s2.id, "SNP002", global_score=200, status="PROCESSED")
    _make_icfes(db, s3.id, "SNP003", global_score=300, status="PENDING_REVIEW")
    db.commit()

    response = client.get("/api/v1/analytics/summary")
    assert response.status_code == 200
    body = response.json()
    assert body["total_processed"] == 3          # all records, no status filter
    assert body["avg_global"] == pytest.approx(300.0, abs=1.0)  # (400+200+300)/3


def test_get_summary_risk_distribution_correct(client, db):
    """Risk distribution buckets: low ≥300, medium 250–299, high <250."""
    s1 = _make_student(db, "R001")
    s2 = _make_student(db, "R002")
    s3 = _make_student(db, "R003")
    _make_icfes(db, s1.id, "RSNP01", global_score=350)   # low
    _make_icfes(db, s2.id, "RSNP02", global_score=270)   # medium
    _make_icfes(db, s3.id, "RSNP03", global_score=220)   # high
    db.commit()

    body = client.get("/api/v1/analytics/summary").json()
    dist = body["risk_distribution"]
    assert dist["low"] == 1
    assert dist["medium"] == 1
    assert dist["high"] == 1


# ── GET /analytics/nivelacion ─────────────────────────────────────────────────

def test_get_nivelacion_empty_db_returns_empty_list(client):
    """Nivelacion on an empty database returns total=0 and empty items."""
    response = client.get("/api/v1/analytics/nivelacion")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 0
    assert body["items"] == []


def test_get_nivelacion_excludes_students_above_all_thresholds(client, db):
    """Students with all scores above thresholds and global ≥ 300 don't appear."""
    s = _make_student(db, "NIV001")
    # All scores above threshold (50), global >= 300
    _make_icfes(db, s.id, "NIVSNP1", global_score=380,
                mathematics=70.0, reading_critical=65.0, english=60.0)
    db.commit()

    response = client.get("/api/v1/analytics/nivelacion")
    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_get_nivelacion_includes_student_below_english_threshold(client, db):
    """Students with english < 50 (threshold) appear in nivelacion results."""
    s = _make_student(db, "NIV002", name="BAJO INGLÉS")
    _make_icfes(db, s.id, "NIVSNP2", global_score=310,
                mathematics=70.0, reading_critical=65.0, english=40.0)
    db.commit()

    response = client.get("/api/v1/analytics/nivelacion")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    item = body["items"][0]
    assert item["full_name"] == "BAJO INGLÉS"
    assert item["english"] == 40.0
    assert item["risk_level"] == "low"   # global=310 >= 300 → low risk


def test_get_nivelacion_risk_level_assigned_correctly(client, db):
    """risk_level reflects global_score: high <250, medium 250-299, low ≥300 (but in list)."""
    s1 = _make_student(db, "NIV003")
    s2 = _make_student(db, "NIV004")
    # Both appear because english < 50; but different global → different risk_level
    _make_icfes(db, s1.id, "NIVSNP3", global_score=230, english=40.0)   # high
    _make_icfes(db, s2.id, "NIVSNP4", global_score=270, english=40.0)   # medium
    db.commit()

    body = client.get("/api/v1/analytics/nivelacion").json()
    assert body["total"] == 2
    levels = {item["global_score"]: item["risk_level"] for item in body["items"]}
    assert levels[230] == "high"
    assert levels[270] == "medium"


def test_get_nivelacion_pagination(client, db):
    """page_size limits items returned; total reflects the full count."""
    for i in range(6):
        s = _make_student(db, f"PG{i:03d}")
        _make_icfes(db, s.id, f"PGSNP{i:04d}", global_score=240, english=30.0)
    db.commit()

    body = client.get("/api/v1/analytics/nivelacion?page=1&page_size=4").json()
    assert body["total"] == 6
    assert len(body["items"]) == 4
