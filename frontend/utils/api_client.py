import os
import requests

API_BASE = os.getenv("API_BASE_URL", "http://localhost:8000")


def _get(path: str, params: dict | None = None) -> dict:
    r = requests.get(f"{API_BASE}{path}", params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def _post(path: str, json: dict | None = None) -> dict:
    r = requests.post(f"{API_BASE}{path}", json=json, timeout=30)
    r.raise_for_status()
    return r.json()


def health() -> dict:
    return _get("/health")

def get_programs() -> list:
    return _get("/api/v1/programs/")

def get_cohorts() -> list:
    return _get("/api/v1/admissions/cohorts")

def get_students(cohort=None, program_code=None, risk_level=None, search=None, page=1, page_size=50) -> dict:
    params = {k: v for k, v in {
        "cohort": cohort, "program_code": program_code, "risk_level": risk_level,
        "search": search, "page": page, "page_size": page_size,
    }.items() if v}
    return _get("/api/v1/students/", params=params)

def get_student(student_id: str) -> dict:
    return _get(f"/api/v1/students/{student_id}")

def update_student_icfes(student_id: str, data: dict) -> dict:
    r = requests.put(f"{API_BASE}/api/v1/students/{student_id}/icfes", json=data, timeout=30)
    r.raise_for_status()
    return r.json()

def get_pending_review(cohort=None) -> dict:
    params = {"cohort": cohort} if cohort else {}
    return _get("/api/v1/processing-logs/pending-review", params=params)

def get_processing_logs(status=None, cohort=None, page=1) -> dict:
    params = {k: v for k, v in {"status": status, "cohort": cohort, "page": page}.items() if v}
    return _get("/api/v1/processing-logs/", params=params)

# --- Upload ---

def upload_single_pdf(file_bytes: bytes, filename: str, cohort: str, program_code: str) -> dict:
    r = requests.post(
        f"{API_BASE}/api/v1/upload/single",
        files={"file": (filename, file_bytes, "application/pdf")},
        data={"cohort": cohort, "program_code": program_code},
        timeout=120,
    )
    r.raise_for_status()
    return r.json()

def upload_roster(file_bytes: bytes, filename: str, program_code: str, cohort: str | None = None) -> dict:
    mime = "text/csv" if filename.lower().endswith(".csv") else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    data = {"program_code": program_code}
    if cohort:
        data["cohort"] = cohort
    r = requests.post(
        f"{API_BASE}/api/v1/upload/roster",
        files={"file": (filename, file_bytes, mime)},
        data=data,
        timeout=60,
    )
    r.raise_for_status()
    return r.json()

def upload_batch_pdf(files: list[tuple[str, bytes]], cohort: str, program_code: str) -> dict:
    files_form = [("files", (name, data, "application/pdf")) for name, data in files]
    r = requests.post(
        f"{API_BASE}/api/v1/upload/batch",
        files=files_form,
        data={"cohort": cohort, "program_code": program_code},
        timeout=600,
    )
    r.raise_for_status()
    return r.json()

def get_job_status(job_id: str) -> dict:
    return _get(f"/api/v1/upload/job/{job_id}")

# --- Analytics ---

def get_analytics_summary(cohort: str | None = None, program_code: str | None = None) -> dict:
    params = {k: v for k, v in {"cohort": cohort, "program_code": program_code}.items() if v}
    return _get("/api/v1/analytics/summary", params=params)

def get_analytics_by_program(cohort: str | None = None) -> list:
    params = {"cohort": cohort} if cohort else {}
    return _get("/api/v1/analytics/by-program", params=params)

def get_analytics_territorial(cohort: str | None = None) -> dict:
    params = {"cohort": cohort} if cohort else {}
    return _get("/api/v1/analytics/territorial", params=params)

def get_thresholds() -> dict:
    return _get("/api/v1/analytics/thresholds")

def get_nivelacion(cohort: str | None = None, program_code: str | None = None, page: int = 1, page_size: int = 200) -> dict:
    params = {k: v for k, v in {
        "cohort": cohort, "program_code": program_code,
        "page": page, "page_size": page_size,
    }.items() if v}
    return _get("/api/v1/analytics/nivelacion", params=params)
