from fastapi import APIRouter, status, HTTPException, Query

from app.schemas.transcription import Transcription

from fastapi import UploadFile, File
from app.services.deepgram_service import (
    transcribe_audio,
    DeepgramServiceError
)

transcriptions_router = APIRouter(prefix="/transcriptions", tags=["Transcriptions"])

MAX_AUDIO_SIZE = 20 * 1024 * 1024  # 20 Mo

ALLOWED_AUDIO_TYPES = {
    ".wav": {"audio/wav", "audio/x-wav"},
    ".mp3": {"audio/mpeg"},
    ".m4a": {"audio/mp4", "audio/x-m4a"},
    ".ogg": {"audio/ogg"},
    ".flac": {"audio/flac", "audio/x-flac"},
    ".webm": {"audio/webm"},
}

@transcriptions_router.post(
    "/audio",
    response_model=Transcription,
    status_code=status.HTTP_201_CREATED
)
def create_transcription_from_audio(audio_file: UploadFile = File(...)):

    filename = audio_file.filename
    if not filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename is missing"
        )

    extension = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if extension not in ALLOWED_AUDIO_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported audio format"
        )

    if audio_file.content_type not in ALLOWED_AUDIO_TYPES[extension]:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Invalid content type"
        )
    audio_data = audio_file.file.read(MAX_AUDIO_SIZE + 1)

    if not audio_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Empty audio file"
        )

    if len(audio_data) > MAX_AUDIO_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_PAYLOAD_TOO_LARGE,
            detail="Audio file too large"
        )

    try:
        text = transcribe_audio(audio_data)
    except DeepgramServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(e)
        ) from e

    if not text.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No speech detected"
        )

    transcription = Transcription(text=text)

    return transcription
