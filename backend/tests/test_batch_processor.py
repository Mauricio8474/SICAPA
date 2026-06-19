"""
Unit tests for BatchProcessor.

All I/O and service dependencies are mocked — these tests verify that
BatchProcessor correctly generates a job_id, delegates to IngestionService,
and handles path filtering.
"""
import uuid
from pathlib import Path
from unittest.mock import MagicMock, call, patch

import pytest


def test_process_batch_returns_valid_uuid_job_id(tmp_path):
    """process_batch always returns a valid UUID string."""
    pdfs = [tmp_path / "a.pdf", tmp_path / "b.pdf"]
    for p in pdfs:
        p.write_bytes(b"%PDF-1.4")

    with patch("app.services.batch_processor.IngestionService.ingest_pdf"), \
         patch("app.services.batch_processor.SessionLocal", return_value=MagicMock()):
        from app.services.batch_processor import BatchProcessor
        job_id = BatchProcessor.process_batch(pdfs, "2024-2", "IDIA")

    assert isinstance(job_id, str)
    parsed = uuid.UUID(job_id)   # raises ValueError if not a valid UUID
    assert str(parsed) == job_id


def test_process_batch_submits_all_paths(tmp_path):
    """Each path in the list is submitted to IngestionService exactly once."""
    pdfs = [tmp_path / f"file{i}.pdf" for i in range(3)]
    for p in pdfs:
        p.write_bytes(b"%PDF-1.4")

    # BatchProcessor pre-creates QUEUED logs (SessionLocal) then submits to ThreadPoolExecutor
    with patch("app.services.batch_processor.SessionLocal", return_value=MagicMock()), \
         patch("app.services.batch_processor.ThreadPoolExecutor") as mock_executor_cls:
        mock_executor = MagicMock()
        mock_executor_cls.return_value = mock_executor   # ThreadPoolExecutor(...) → mock_executor

        from app.services.batch_processor import BatchProcessor
        BatchProcessor.process_batch(pdfs, "2024-2", "IDIA")

        # submit() called once per PDF
        assert mock_executor.submit.call_count == 3
        # shutdown(wait=False) called at the end
        mock_executor.shutdown.assert_called_once_with(wait=False)


def test_process_batch_same_job_id_for_all_files(tmp_path):
    """All files in a batch share the same job_id."""
    pdfs = [tmp_path / "x.pdf", tmp_path / "y.pdf"]
    for p in pdfs:
        p.write_bytes(b"%PDF")

    captured_job_ids: list[str] = []

    def capture(db, path, cohort, program_code, job_id=None):
        if job_id:
            captured_job_ids.append(job_id)

    mock_db = MagicMock()
    mock_db.__enter__ = lambda s: s
    mock_db.__exit__ = MagicMock(return_value=False)

    with patch("app.services.batch_processor.IngestionService.ingest_pdf",
               side_effect=capture), \
         patch("app.services.batch_processor.SessionLocal", return_value=mock_db):
        from app.services.batch_processor import BatchProcessor

        with patch("app.services.batch_processor.ThreadPoolExecutor") as mock_exec_cls:
            mock_exec = MagicMock()
            mock_exec_cls.return_value = mock_exec
            tasks: list = []
            mock_exec.submit.side_effect = lambda fn, path: tasks.append((fn, path))
            mock_exec.shutdown = MagicMock()

            job_id = BatchProcessor.process_batch(pdfs, "2024-2", "IDIA")

            # Execute the submitted tasks synchronously
            for fn, path in tasks:
                fn(path)

    assert all(jid == job_id for jid in captured_job_ids)
