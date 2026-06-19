"""
API integration tests for the /api/v1/upload endpoints.

IngestionService and BatchProcessor are mocked so these tests focus on:
- HTTP routing and status codes
- Request validation (file type, missing fields)
- Correct wiring between endpoint and service layer
- Job status endpoint behaviour
"""
import uuid
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


def _fake_log(status="SUCCESS", filename="test.pdf", log_id=None):
    log = MagicMock()
    log.id = log_id or uuid.uuid4()
    log.status = status
    log.filename = filename
    return log


# ── /upload/single ─────────────────────────────────────────────────────────────

def test_upload_rejects_non_pdf_file(client):
    """Files that are not .pdf must be rejected with HTTP 400."""
    response = client.post(
        "/api/v1/upload/single",
        files={"file": ("foto.jpg", b"not a pdf", "image/jpeg")},
        data={"cohort": "2024-2", "program_code": "IDIA"},
    )
    assert response.status_code == 400
    assert "PDF" in response.json()["detail"]


def test_upload_single_returns_success_status(client):
    """Successful ingestion → HTTP 200 with status=SUCCESS and correct filename."""
    fake = _fake_log(status="SUCCESS", filename="result.pdf")

    with patch("app.api.v1.endpoints.upload._save_upload", return_value=Path("/tmp/result.pdf")), \
         patch("app.api.v1.endpoints.upload.IngestionService.ingest_pdf", return_value=fake):
        response = client.post(
            "/api/v1/upload/single",
            files={"file": ("result.pdf", b"%PDF-1.4", "application/pdf")},
            data={"cohort": "2024-2", "program_code": "IDIA"},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "SUCCESS"
    assert body["filename"] == "result.pdf"
    assert "log_id" in body


def test_upload_single_propagates_rejected_status(client):
    """Format A PDFs are rejected by the service; the endpoint must relay that status."""
    fake = _fake_log(status="REJECTED", filename="captura.pdf")

    with patch("app.api.v1.endpoints.upload._save_upload", return_value=Path("/tmp/captura.pdf")), \
         patch("app.api.v1.endpoints.upload.IngestionService.ingest_pdf", return_value=fake):
        response = client.post(
            "/api/v1/upload/single",
            files={"file": ("captura.pdf", b"%PDF-1.4", "application/pdf")},
            data={"cohort": "2024-2", "program_code": "IDIA"},
        )

    assert response.status_code == 200
    assert response.json()["status"] == "REJECTED"


def test_upload_single_propagates_failed_status(client):
    """Extraction failures propagate as status=FAILED (not HTTP 5xx)."""
    fake = _fake_log(status="FAILED", filename="bad.pdf")

    with patch("app.api.v1.endpoints.upload._save_upload", return_value=Path("/tmp/bad.pdf")), \
         patch("app.api.v1.endpoints.upload.IngestionService.ingest_pdf", return_value=fake):
        response = client.post(
            "/api/v1/upload/single",
            files={"file": ("bad.pdf", b"%PDF-1.4", "application/pdf")},
            data={"cohort": "2024-2", "program_code": "IDIA"},
        )

    assert response.status_code == 200
    assert response.json()["status"] == "FAILED"


# ── /upload/batch ──────────────────────────────────────────────────────────────

def test_upload_batch_returns_202_with_job_id(client):
    """Valid batch of PDFs → HTTP 202 with job_id and total count."""
    job_id = str(uuid.uuid4())

    with patch("app.api.v1.endpoints.upload._save_upload", return_value=Path("/tmp/f.pdf")), \
         patch("app.api.v1.endpoints.upload.BatchProcessor.process_batch", return_value=job_id):
        response = client.post(
            "/api/v1/upload/batch",
            files=[
                ("files", ("a.pdf", b"%PDF", "application/pdf")),
                ("files", ("b.pdf", b"%PDF", "application/pdf")),
            ],
            data={"cohort": "2024-2", "program_code": "IDIA"},
        )

    assert response.status_code == 202
    body = response.json()
    assert body["job_id"] == job_id
    assert body["total"] == 2


def test_upload_batch_rejects_when_no_valid_pdfs(client):
    """Batch with no .pdf files → HTTP 400."""
    response = client.post(
        "/api/v1/upload/batch",
        files=[("files", ("data.csv", b"a,b,c", "text/csv"))],
        data={"cohort": "2024-2", "program_code": "IDIA"},
    )
    assert response.status_code == 400


# ── /upload/job/{job_id} ───────────────────────────────────────────────────────

def test_job_status_not_found_returns_404(client):
    """Non-existent job_id → HTTP 404."""
    response = client.get(f"/api/v1/upload/job/{uuid.uuid4()}")
    assert response.status_code == 404


def test_job_status_returns_summary_when_found(client, db):
    """Existing job with known logs → correct percent_complete and counts."""
    from app.models.processing_log import PDFProcessingLog

    job_id = str(uuid.uuid4())
    for status in ("SUCCESS", "SUCCESS", "FAILED"):
        db.add(PDFProcessingLog(
            filename=f"{status}.pdf", file_hash=f"hash_{status}_{uuid.uuid4().hex[:8]}",
            status=status, cohort="2024-2", program_code="IDIA", job_id=job_id,
        ))
    db.commit()

    response = client.get(f"/api/v1/upload/job/{job_id}")
    assert response.status_code == 200
    body = response.json()
    assert body["job_id"] == job_id
    assert body["total"] == 3
    assert body["success"] == 2
    assert body["failed"] == 1
    assert body["status"] == "DONE"
    assert body["percent_complete"] == 100.0
