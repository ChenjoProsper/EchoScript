from pydantic import BaseModel,Field
from datetime import datetime,timezone

class Transcription(BaseModel):
    id: int
    text: str
    date_created: datetime = Field(default_factory = lambda: datetime.now(timezone.utc))


class TranscriptionCreate(BaseModel):
    text: str