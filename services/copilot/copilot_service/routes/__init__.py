from fastapi import APIRouter

from .copilot import router as copilot_router
from .health import router as health_router
from .internal import router as internal_router

router = APIRouter()
router.include_router(health_router)
router.include_router(internal_router)
router.include_router(copilot_router, prefix="/copilot", tags=["copilot"])

__all__ = ["router"]
