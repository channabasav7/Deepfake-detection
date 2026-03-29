from fastapi import APIRouter
from src.api.endpoints import provenance, upload, detect

api_router = APIRouter()
api_router.include_router(upload.router, prefix="/upload", tags=["upload"])
api_router.include_router(provenance.router, prefix="/provenance", tags=["provenance"])
api_router.include_router(detect.router, prefix="/detect", tags=["detect"])
