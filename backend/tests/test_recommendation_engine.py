"""
Sprint 6 — Motor de Recomendaciones.

Pruebas unitarias que no requieren base de datos — usan objetos ICFESResult
sintéticos y validan la lógica de generación de recomendaciones.
"""
import uuid
from unittest.mock import MagicMock, patch

import pytest


def _make_result(**kwargs) -> object:
    """Construct a minimal ICFESResult-like object."""
    defaults = dict(
        student_id=uuid.uuid4(),
        global_score=300,
        mathematics=60.0,
        reading_critical=60.0,
        english=60.0,
        social_citizens=60.0,
        natural_sciences=60.0,
    )
    defaults.update(kwargs)
    obj = MagicMock()
    for k, v in defaults.items():
        setattr(obj, k, v)
    return obj


def _mock_settings(**overrides):
    defaults = dict(
        THRESHOLD_MATHEMATICS=50.0,
        THRESHOLD_READING=50.0,
        THRESHOLD_ENGLISH=50.0,
        RISK_LOW=300,
        RISK_MEDIUM=250,
    )
    defaults.update(overrides)
    m = MagicMock()
    for k, v in defaults.items():
        setattr(m, k, v)
    return m


# ---------------------------------------------------------------------------
# _specs_from_result — unit tests without DB
# ---------------------------------------------------------------------------

def test_no_recos_when_all_above_threshold():
    """Student with all scores above thresholds gets no recommendations."""
    from app.services.recommendation_engine import _specs_from_result

    result = _make_result(global_score=350, mathematics=70, reading_critical=65, english=55)
    with patch("app.services.recommendation_engine.settings", _mock_settings()):
        specs = _specs_from_result(result)

    types = [s.rtype for s in specs]
    assert "NIVELACION_MATEMATICAS" not in types
    assert "NIVELACION_LECTURA" not in types
    assert "NIVELACION_INGLES" not in types
    assert "RIESGO_ACADEMICO" not in types


def test_subject_recos_generated_when_below_threshold():
    """Each area below its threshold produces one recommendation."""
    from app.services.recommendation_engine import _specs_from_result

    result = _make_result(global_score=310, mathematics=40, reading_critical=45, english=35)
    with patch("app.services.recommendation_engine.settings", _mock_settings()):
        specs = _specs_from_result(result)

    types = [s.rtype for s in specs]
    assert "NIVELACION_MATEMATICAS" in types
    assert "NIVELACION_LECTURA" in types
    assert "NIVELACION_INGLES" in types


def test_priority_high_when_gap_gte_15():
    """Score 15+ below threshold → priority HIGH."""
    from app.services.recommendation_engine import _specs_from_result

    result = _make_result(global_score=310, mathematics=34, reading_critical=60, english=60)
    with patch("app.services.recommendation_engine.settings", _mock_settings()):
        specs = _specs_from_result(result)

    mat = next(s for s in specs if s.rtype == "NIVELACION_MATEMATICAS")
    assert mat.priority == "HIGH"   # 50 - 34 = 16 >= 15


def test_priority_medium_when_gap_lt_15():
    """Score < 15 below threshold → priority MEDIUM."""
    from app.services.recommendation_engine import _specs_from_result

    result = _make_result(global_score=310, mathematics=42, reading_critical=60, english=60)
    with patch("app.services.recommendation_engine.settings", _mock_settings()):
        specs = _specs_from_result(result)

    mat = next(s for s in specs if s.rtype == "NIVELACION_MATEMATICAS")
    assert mat.priority == "MEDIUM"  # 50 - 42 = 8 < 15


def test_riesgo_academico_generated_for_medium_risk():
    """Student with medium risk (RISK_MEDIUM <= global < RISK_LOW) gets RIESGO_ACADEMICO MEDIUM."""
    from app.services.recommendation_engine import _specs_from_result

    result = _make_result(global_score=275, mathematics=60, reading_critical=60, english=60)
    with patch("app.services.recommendation_engine.settings", _mock_settings()):
        specs = _specs_from_result(result)

    riesgo = next((s for s in specs if s.rtype == "RIESGO_ACADEMICO"), None)
    assert riesgo is not None
    assert riesgo.priority == "MEDIUM"


def test_riesgo_academico_high_for_high_risk():
    """Student with global < RISK_MEDIUM gets RIESGO_ACADEMICO HIGH."""
    from app.services.recommendation_engine import _specs_from_result

    result = _make_result(global_score=220, mathematics=60, reading_critical=60, english=60)
    with patch("app.services.recommendation_engine.settings", _mock_settings()):
        specs = _specs_from_result(result)

    riesgo = next((s for s in specs if s.rtype == "RIESGO_ACADEMICO"), None)
    assert riesgo is not None
    assert riesgo.priority == "HIGH"


def test_no_riesgo_academico_for_low_risk():
    """Student with global >= RISK_LOW gets no RIESGO_ACADEMICO."""
    from app.services.recommendation_engine import _specs_from_result

    result = _make_result(global_score=400, mathematics=60, reading_critical=60, english=60)
    with patch("app.services.recommendation_engine.settings", _mock_settings()):
        specs = _specs_from_result(result)

    types = [s.rtype for s in specs]
    assert "RIESGO_ACADEMICO" not in types


def test_reason_contains_score_and_threshold():
    """Reason string must include the extracted score and configured threshold."""
    from app.services.recommendation_engine import _specs_from_result

    result = _make_result(global_score=310, mathematics=38, reading_critical=60, english=60)
    with patch("app.services.recommendation_engine.settings", _mock_settings()):
        specs = _specs_from_result(result)

    mat = next(s for s in specs if s.rtype == "NIVELACION_MATEMATICAS")
    assert "38" in mat.reason
    assert "50" in mat.reason


# ---------------------------------------------------------------------------
# RecommendationEngine.generate — integration (mocked DB)
# ---------------------------------------------------------------------------

def test_generate_inserts_records():
    """generate() must db.add() one Recommendation per spec."""
    from app.services.recommendation_engine import RecommendationEngine

    result = _make_result(global_score=240, mathematics=35, reading_critical=40, english=30)
    db = MagicMock()
    db.query.return_value.filter.return_value.update.return_value = None

    with patch("app.services.recommendation_engine.settings", _mock_settings()):
        records = RecommendationEngine.generate(db, result, cohort="2024-2")

    assert len(records) >= 1
    assert db.add.call_count == len(records)
    for rec in records:
        assert rec.student_id == result.student_id
        assert rec.active is True
        assert rec.cohort == "2024-2"


def test_generate_deactivates_previous():
    """generate() must call update({"active": False}) on previous records."""
    from app.services.recommendation_engine import RecommendationEngine

    result = _make_result(global_score=400, mathematics=60, reading_critical=60, english=60)
    db = MagicMock()
    update_mock = db.query.return_value.filter.return_value.update

    with patch("app.services.recommendation_engine.settings", _mock_settings()):
        RecommendationEngine.generate(db, result)

    update_mock.assert_called_once_with({"active": False})
