from fastapi import APIRouter, status, HTTPException, Query

from app.schemas.transcription import TranscriptionBase, TranscriptionCreate, TranscriptionPage

from app.services.transcription_service import (
    get_all_transcriptions as get_all_transcriptions_service,
    get_transcription_by_id as get_transcription_by_id_service,
    create_transcription as create_transcription_service,
    delete_transcription as delete_transcription_service,
    update_transcription as update_transcription_service,
)
from app.database.connection import SessionDep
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

@transcriptions_router.get("/", response_model=TranscriptionPage)
def get_transcriptions(session: SessionDep, skip: int = Query(default=0, ge=0), limit: int = Query(default=10, ge=1, le=100)):
    return get_all_transcriptions_service(session, skip, limit)

@transcriptions_router.post("/", response_model=TranscriptionBase, status_code=status.HTTP_201_CREATED)
def create_transcription(transcription: TranscriptionCreate, session: SessionDep):
    return create_transcription_service(session, transcription)

@transcriptions_router.get("/{transcription_id}", response_model=TranscriptionBase)
def get_transcription_by_id(transcription_id: int, session: SessionDep):
    transcription = get_transcription_by_id_service(session, transcription_id)
    if not transcription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transcription not found"
        )
    return transcription


@transcriptions_router.delete("/{transcription_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transcription(transcription_id: int, session: SessionDep):
    if not delete_transcription_service(session, transcription_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transcription not found"
        )

@transcriptions_router.put("/{transcription_id}", response_model=TranscriptionBase)
def update_transcription(transcription_id: int, updated_transcription: TranscriptionCreate, session: SessionDep):
    transcription = update_transcription_service(session, transcription_id, updated_transcription)
    if not transcription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transcription not found"
        )
    return transcription

@transcriptions_router.post(
    "/audio",
    response_model=TranscriptionBase,
    status_code=status.HTTP_201_CREATED
)
def create_transcription_from_audio(
    session: SessionDep,
    audio_file: UploadFile = File(...)
):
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

    transcription = TranscriptionCreate(text=text)

    return create_transcription_service(session, transcription)

