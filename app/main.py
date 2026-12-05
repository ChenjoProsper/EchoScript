from fastapi import FastAPI
from conf.settings import APP_NAME, APP_VERSION
from app.routes.health import router
from app.routes.transcriptions import transcriptions_router
from fastapi.staticfiles import StaticFiles
from app.routes.realtime import router as realtime_router

app = FastAPI(title=APP_NAME, version=APP_VERSION)

app.include_router(router)
app.include_router(transcriptions_router)
app.include_router(realtime_router)

app.mount("/", StaticFiles(directory="static",html=True), name="static")
