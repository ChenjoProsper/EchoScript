from app.schemas.transcription import TranscriptionCreate, TranscriptionPage,TranscriptionBase
from app.models.transcription import Transcription as TranscriptionModel
from sqlmodel import Session, select,func



def get_all_transcriptions(session: Session, skip: int, limit: int) -> TranscriptionPage:
    statement = select(TranscriptionModel).offset(skip).limit(limit)
    transcriptions = session.exec(statement).all()
    total = session.exec(
        select(func.count()).select_from(TranscriptionModel)
    ).one()
    trans : list[TranscriptionBase] = [TranscriptionBase.model_validate(transcription) for transcription in transcriptions]
    return TranscriptionPage(items=trans, total=total, skip=skip, limit=limit)

def get_transcription_by_id(session: Session, transcription_id: int):
    return session.get(TranscriptionModel, transcription_id)

def create_transcription(session: Session, transcription: TranscriptionCreate):
    new_transcription = TranscriptionModel(text=transcription.text)
    session.add(new_transcription)
    session.commit()
    session.refresh(new_transcription)
    return new_transcription

def delete_transcription(session: Session, transcription_id: int):
    transcription = get_transcription_by_id(session, transcription_id)
    if transcription:
        session.delete(transcription)
        session.commit()
        return True
    return False

def update_transcription(session: Session, transcription_id: int, updated_transcription: TranscriptionCreate):
    transcription = get_transcription_by_id(session, transcription_id)
    if transcription:
        transcription.text = updated_transcription.text
        session.commit()
        session.refresh(transcription)
        return transcription
    return None
