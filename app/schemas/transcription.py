from pydantic import BaseModel,Field, ConfigDict
from datetime import datetime


class TranscriptionBase(BaseModel):
    id: int
    text: str
    date_created: datetime
    model_config = ConfigDict(from_attributes=True)

class TranscriptionCreate(BaseModel):
    text: str = Field(
        min_length=1,
        max_length=10000,
        description="Contenu de la transcription"
    )

class TranscriptionPage(BaseModel):
    total: int
    skip: int
    limit: int
    items: list[TranscriptionBase]
    model_config = ConfigDict(from_attributes=True)

