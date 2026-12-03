from datetime import datetime,timezone
from sqlmodel import Field, SQLModel

class Transcription(SQLModel, table = True):
    id: int | None = Field(default=None, primary_key=True)
    text: str
    date_created: datetime = Field(default_factory = lambda: datetime.now(timezone.utc))
