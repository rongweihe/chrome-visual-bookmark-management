from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import STATIC_DIR
from app.database import init_database
from app.repositories.bookmark_repository import BookmarkRepository
from app.web.routes_api import router as api_router
from app.web.routes_pages import router as pages_router


def create_app() -> FastAPI:
    init_database()
    BookmarkRepository().ensure_root()

    app = FastAPI(title="Chrome Visual Bookmark Management")
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    app.include_router(pages_router)
    app.include_router(api_router)
    return app


app = create_app()

