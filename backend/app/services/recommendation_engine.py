from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.config import settings
from app.models.icfes_result import ICFESResult
from app.models.recommendation import Recommendation


@dataclass
class _RecoSpec:
    rtype: str
    priority: str
    reason: str


def _specs_from_result(result: ICFESResult) -> list[_RecoSpec]:
    specs: list[_RecoSpec] = []

    def _area(score: float, threshold: float, rtype: str, label: str) -> None:
        if score < threshold:
            gap = threshold - score
            priority = "HIGH" if gap >= 15 else "MEDIUM"
            specs.append(_RecoSpec(
                rtype=rtype,
                priority=priority,
                reason=f"{label}: {score:.0f}/100 (umbral configurado: {threshold:.0f})",
            ))

    _area(result.mathematics, settings.THRESHOLD_MATHEMATICS, "NIVELACION_MATEMATICAS", "Matemáticas")
    _area(result.reading_critical, settings.THRESHOLD_READING, "NIVELACION_LECTURA", "Lectura Crítica")
    _area(result.english, settings.THRESHOLD_ENGLISH, "NIVELACION_INGLES", "Inglés")

    if result.global_score < settings.RISK_LOW:
        priority = "HIGH" if result.global_score < settings.RISK_MEDIUM else "MEDIUM"
        label = "alto" if priority == "HIGH" else "medio"
        specs.append(_RecoSpec(
            rtype="RIESGO_ACADEMICO",
            priority=priority,
            reason=f"Puntaje global {result.global_score}/500 — riesgo {label}",
        ))

    return specs


class RecommendationEngine:

    @staticmethod
    def generate(
        db: Session,
        result: ICFESResult,
        cohort: str | None = None,
    ) -> list[Recommendation]:
        """Regenerate recommendations for a student from their ICFES result.

        Deactivates any previous active recommendations before inserting new ones.
        """
        db.query(Recommendation).filter(
            Recommendation.student_id == result.student_id,
            Recommendation.active.is_(True),
        ).update({"active": False})

        records: list[Recommendation] = []
        for spec in _specs_from_result(result):
            rec = Recommendation(
                student_id=result.student_id,
                recommendation_type=spec.rtype,
                priority=spec.priority,
                reason=spec.reason,
                cohort=cohort,
                active=True,
            )
            db.add(rec)
            records.append(rec)

        return records
