from fastapi import APIRouter

from backend.routers import complaints, search, system

api_router = APIRouter(prefix="/api")
api_router.include_router(system.router)
api_router.include_router(complaints.router)
api_router.include_router(search.router)
