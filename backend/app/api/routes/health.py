"""Health check: is the API up, and can it reach the database?"""

from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db

router = APIRouter(tags=["Health"])


class HealthOut(BaseModel):
    status: Literal["ok"]
    version: str
    environment: str
    database: Literal["ok", "unavailable"]


@router.get("/health", response_model=HealthOut, summary="Check that the API is running")
def health(db: Session = Depends(get_db)) -> HealthOut:
    """Always answers while the API is up. `database` says whether a test query succeeded."""
    settings = get_settings()
    try:
        db.execute(text("SELECT 1"))
        database = "ok"
    except SQLAlchemyError:
        database = "unavailable"
    return HealthOut(status="ok", version=settings.app_version, environment=settings.environment, database=database)
