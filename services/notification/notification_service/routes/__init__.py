from fastapi import APIRouter

from .health import router as health_router
from .internal import router as internal_router
from .notification import router as notification_router
from .preference import router as preference_router

router = APIRouter()
router.include_router(health_router)
router.include_router(internal_router)
router.include_router(preference_router)
router.include_router(notification_router)

__all__ = ["router"]
