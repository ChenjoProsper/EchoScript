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

transcriptions_router = APIRouter(prefix="/transcriptions", tags=["Transcriptions"])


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