from fastapi import FastAPI
from conf.settings import APP_NAME, APP_VERSION
from app.routes.health import router
from app.routes.transcriptions import transcriptions_router
from app.database.connection import create_db_and_tables
from app.models.transcription import Transcription
from fastapi.staticfiles import StaticFiles
from app.routes.realtime import router as realtime_router

app = FastAPI(title=APP_NAME, version=APP_VERSION)

app.include_router(router)
app.include_router(transcriptions_router)
app.include_router(realtime_router)

app.mount("/", StaticFiles(directory="static",html=True), name="static")

@app.on_event("startup")
def on_startup():
    create_db_and_tables()
