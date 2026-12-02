from fastapi import APIRouter
from conf.settings import APP_NAME, APP_VERSION

router = APIRouter()

@router.get("/health")
async def health():
    return {
        "status": "ok",
        "app": APP_NAME,
        "version": APP_VERSION
    }