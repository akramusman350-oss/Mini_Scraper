from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


class Movie(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    thumbnail_url: Optional[str] = None
    genres: Optional[str] = None          # comma-separated string, e.g. "Mystery"
    release_year: Optional[int] = None    # star rating 1-5 used as numeric proxy
    source_url: str = Field(unique=True)  # UNIQUE CONSTRAINT — critical for dedup
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ScraperMeta(SQLModel, table=True):
    __tablename__ = "scraper_meta"

    id: Optional[int] = Field(default=None, primary_key=True)
    last_scraped_at: Optional[datetime] = None
