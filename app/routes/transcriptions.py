from fastapi import APIRouter

from app.schemas.transcription import Transcription, TranscriptionCreate

transcriptions_router = APIRouter(prefix="/transcriptions", tags=["Transcriptions"])

t1 = Transcription(id=1, text="Bonjour, bienvenue sur EchoScript")
t2 = Transcription(id=2, text="Ceci est un test de transcription")

T = [t1, t2]


@transcriptions_router.get("/", response_model=list[Transcription])
async def get_transcriptions():
    return T

@transcriptions_router.post("/", response_model=Transcription)
async def create_transcription(transcription: TranscriptionCreate):
    new_id = len(T) + 1
    new_transcription = Transcription(id=new_id, text=transcription.text)
    T.append(new_transcription)
    return new_transcription