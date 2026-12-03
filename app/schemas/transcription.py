from pydantic import BaseModel,Field, ConfigDict
from datetime import datetime,timezone

class Transcription(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    text: str
    date_created: datetime = Field(default_factory = lambda: datetime.now(timezone.utc))


class TranscriptionCreate(BaseModel):
    text: str