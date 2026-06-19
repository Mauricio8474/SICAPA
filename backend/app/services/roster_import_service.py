"""
Bulk roster import from Q10 academic system exports (Excel/CSV).

Supports two formats:
  - Q10 export: detected by 'Numero_identificacion' column
  - Simple SICAPA template: columns documento_tipo, documento_numero, nombre_completo, [cohorte]
"""
from __future__ import annotations

from dataclasses import dataclass, field
from io import BytesIO
from typing import Optional

import pandas as pd
from sqlalchemy.orm import Session

from app.models.admission import Admission
from app.models.program import Program
from app.models.student import Student

# Q10 numeric doc type → SICAPA doc type
_Q10_DOC_TYPES: dict[str, str] = {
    "1": "CC",
    "2": "TI",
    "3": "CE",
    "4": "PA",
    "5": "PPT",
    "6": "PEP",
}


@dataclass
class RosterImportResult:
    created: int = 0
    updated: int = 0
    admissions_created: int = 0
    skipped: int = 0
    errors: list[str] = field(default_factory=list)
    cohort_detected: str | None = None


def _build_q10_full_name(row: pd.Series) -> str:
    parts = [
        str(row.get("Primer_apellido") or "").strip(),
        str(row.get("Segundo_apellido") or "").strip(),
        str(row.get("Primer_nombre") or "").strip(),
        str(row.get("Segundo_nombre") or "").strip(),
    ]
    return " ".join(p for p in parts if p and p.lower() not in ("nan", "none")).upper()


def _map_doc_type(raw: str | int | None) -> str:
    if raw is None:
        return "CC"
    return _Q10_DOC_TYPES.get(str(raw).strip(), "CC")


def _read_dataframe(file_bytes: bytes, extension: str) -> pd.DataFrame:
    buf = BytesIO(file_bytes)
    if extension in (".xlsx", ".xls"):
        return pd.read_excel(buf, dtype=str)
    return pd.read_csv(buf, dtype=str, encoding="utf-8-sig")


class RosterImportService:

    @staticmethod
    def import_from_bytes(
        db: Session,
        file_bytes: bytes,
        extension: str,
        program_code: str,
        cohort: Optional[str] = None,
    ) -> RosterImportResult:
        df = _read_dataframe(file_bytes, extension)

        if "Numero_identificacion" in df.columns:
            return RosterImportService._import_q10(db, df, program_code, cohort)
        return RosterImportService._import_simple(db, df, program_code, cohort)

    # ── Q10 format ──────────────────────────────────────────────────────────

    @staticmethod
    def _import_q10(
        db: Session,
        df: pd.DataFrame,
        program_code: str,
        cohort: Optional[str],
    ) -> RosterImportResult:
        result = RosterImportResult()

        program = db.query(Program).filter(Program.code == program_code).first()
        if not program:
            result.errors.append(f"Programa '{program_code}' no encontrado en la base de datos")
            return result

        # Detect cohort from file
        if not cohort and "Nombre_periodo" in df.columns:
            vals = df["Nombre_periodo"].dropna()
            if not vals.empty:
                cohort = str(vals.iloc[0]).strip()

        if not cohort:
            result.errors.append(
                "No se pudo determinar la cohorte. "
                "Proporciona una cohorte manualmente o asegúrate de que el archivo "
                "tenga la columna 'Nombre_periodo'."
            )
            return result

        result.cohort_detected = cohort

        for idx, row in df.iterrows():
            doc_num = str(row.get("Numero_identificacion") or "").strip()
            if not doc_num or doc_num.lower() in ("nan", "none", ""):
                result.skipped += 1
                continue

            doc_type = _map_doc_type(row.get("Codigo_tipo_identificacion"))
            full_name = _build_q10_full_name(row)
            if not full_name:
                result.errors.append(f"Fila {idx + 2}: nombre vacío para documento {doc_num}")
                result.skipped += 1
                continue

            raw_gender = str(row.get("Genero") or "").strip().upper()
            gender = raw_gender if raw_gender in ("M", "F") else None

            result = _upsert_student_and_admission(
                db, result, doc_num, doc_type, full_name, program, cohort, gender=gender
            )

        db.commit()
        return result

    # ── Simple SICAPA template ──────────────────────────────────────────────

    @staticmethod
    def _import_simple(
        db: Session,
        df: pd.DataFrame,
        program_code: str,
        cohort: Optional[str],
    ) -> RosterImportResult:
        result = RosterImportResult()

        required = {"documento_numero", "nombre_completo"}
        missing = required - set(df.columns)
        if missing:
            result.errors.append(
                f"Columnas requeridas faltantes: {missing}. "
                "Formato esperado: documento_tipo, documento_numero, nombre_completo, [cohorte]. "
                "Para archivos Q10, asegúrate de que tengan la columna 'Numero_identificacion'."
            )
            return result

        program = db.query(Program).filter(Program.code == program_code).first()
        if not program:
            result.errors.append(f"Programa '{program_code}' no encontrado en la base de datos")
            return result

        if not cohort and "cohorte" in df.columns:
            vals = df["cohorte"].dropna()
            if not vals.empty:
                cohort = str(vals.iloc[0]).strip()

        if not cohort:
            result.errors.append("No se pudo determinar la cohorte.")
            return result

        result.cohort_detected = cohort

        for idx, row in df.iterrows():
            doc_num = str(row.get("documento_numero") or "").strip()
            if not doc_num or doc_num.lower() in ("nan", "none", ""):
                result.skipped += 1
                continue

            doc_type = str(row.get("documento_tipo") or "CC").strip().upper()
            full_name = str(row.get("nombre_completo") or "").strip().upper()
            if not full_name:
                result.errors.append(f"Fila {idx + 2}: nombre vacío")
                result.skipped += 1
                continue

            result = _upsert_student_and_admission(
                db, result, doc_num, doc_type, full_name, program, cohort
            )

        db.commit()
        return result


def _upsert_student_and_admission(
    db: Session,
    result: RosterImportResult,
    doc_num: str,
    doc_type: str,
    full_name: str,
    program: Program,
    cohort: str,
    gender: str | None = None,
) -> RosterImportResult:
    student = db.query(Student).filter(Student.document_number == doc_num).first()
    if student:
        student.full_name = full_name
        student.document_type = doc_type
        if gender:
            student.gender = gender
        result.updated += 1
    else:
        student = Student(
            document_type=doc_type,
            document_number=doc_num,
            full_name=full_name,
            gender=gender,
        )
        db.add(student)
        result.created += 1

    db.flush()

    existing = db.query(Admission).filter(
        Admission.student_id == student.id,
        Admission.program_id == program.id,
        Admission.cohort == cohort,
    ).first()
    if not existing:
        db.add(Admission(
            student_id=student.id,
            program_id=program.id,
            cohort=cohort,
        ))
        result.admissions_created += 1

    return result
