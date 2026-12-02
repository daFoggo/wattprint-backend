from fastapi import APIRouter

from .home import router as home_router
from .internal import router as internal_router

router = APIRouter(prefix="/homes", tags=["homes"])
router.include_router(home_router)

__all__ = ["internal_router", "router"]
