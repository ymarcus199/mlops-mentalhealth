"""Application routers."""

from app.routers.auth import router as auth_router
from app.routers.chat import router as chat_router
from app.routers.geocode import router as geocode_router
from app.routers.health import metrics_router, router as health_router
from app.routers.helplines import router as helplines_router
from app.routers.hospitals import router as hospitals_router
from app.routers.journal import router as journal_router
from app.routers.me import router as me_router
from app.routers.mood import router as mood_router
from app.routers.nutrition import router as nutrition_router
from app.routers.resources import router as resources_router
from app.routers.screening import router as screening_router

__all__ = [
    "auth_router",
    "me_router",
    "chat_router",
    "mood_router",
    "nutrition_router",
    "journal_router",
    "screening_router",
    "resources_router",
    "helplines_router",
    "hospitals_router",
    "geocode_router",
    "health_router",
    "metrics_router",
]
