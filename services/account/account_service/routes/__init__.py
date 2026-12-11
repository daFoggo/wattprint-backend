from fastapi import APIRouter

from .account import router as account_router
from .demo import router as demo_router
from .health import router as health_router
from .home import router as home_router
from .internal import router as internal_router
from .user import router as user_router

router = APIRouter()
for r in (health_router, account_router, user_router, demo_router, home_router, internal_router):
    router.include_router(r)

__all__ = ["router"]
