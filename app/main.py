from fastapi import FastAPI
from sqlmodel import Session, select

from app.database import engine
from app.models import ScraperMeta
from app.routers import auth, movies

app = FastAPI(title="Movie Scraper API", version="1.0.0")

app.include_router(auth.router)
app.include_router(movies.router)


@app.get("/health", tags=["health"])
def health():
    with Session(engine) as session:
        meta = session.exec(select(ScraperMeta)).first()
        last_scraped = meta.last_scraped_at if meta else None
    return {"status": "ok", "last_scraped_at": last_scraped}
