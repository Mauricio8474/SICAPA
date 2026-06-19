from fastapi import APIRouter
from app.api.v1.endpoints import analytics, programs, admissions, students, processing_logs, upload

router = APIRouter(prefix="/api/v1")

router.include_router(programs.router)
router.include_router(admissions.router)
router.include_router(students.router)
router.include_router(processing_logs.router)
router.include_router(upload.router)
router.include_router(analytics.router)
