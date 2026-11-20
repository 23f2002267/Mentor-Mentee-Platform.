"""Collects every route module under the API prefix (/api)."""

from fastapi import APIRouter

from app.api.routes import admin, auth, files, health, me, mentors, notifications, requests, sessions

ROUTERS = [
    health.router,
    auth.router,
    me.router,
    files.router,
    mentors.router,
    requests.router,
    sessions.router,
    notifications.router,
    admin.router,
]

api_router = APIRouter()
for router in ROUTERS:
    api_router.include_router(router)
