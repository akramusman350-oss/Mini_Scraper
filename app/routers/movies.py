from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlmodel import Session, func, select

from app.auth import get_current_user
from app.database import get_session
from app.models import Movie

router = APIRouter(prefix="/movies", tags=["movies"])


class MovieUpdate(BaseModel):
    title: Optional[str] = None
    genres: Optional[str] = None


@router.get("", status_code=200)
def list_movies(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    session: Session = Depends(get_session),
    _: str = Depends(get_current_user),
):
    offset = (page - 1) * limit
    total = session.exec(select(func.count()).select_from(Movie)).one()
    movies = session.exec(select(Movie).offset(offset).limit(limit)).all()
    return {"total": total, "page": page, "limit": limit, "results": movies}


@router.get("/{movie_id}", status_code=200)
def get_movie(
    movie_id: int,
    session: Session = Depends(get_session),
    _: str = Depends(get_current_user),
):
    movie = session.get(Movie, movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    return movie


@router.patch("/{movie_id}", status_code=200)
def update_movie(
    movie_id: int,
    payload: MovieUpdate,
    session: Session = Depends(get_session),
    _: str = Depends(get_current_user),
):
    movie = session.get(Movie, movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    if payload.title is not None:
        movie.title = payload.title
    if payload.genres is not None:
        movie.genres = payload.genres
    movie.updated_at = datetime.utcnow()
    session.add(movie)
    session.commit()
    session.refresh(movie)
    return movie


@router.delete("/{movie_id}", status_code=204)
def delete_movie(
    movie_id: int,
    session: Session = Depends(get_session),
    _: str = Depends(get_current_user),
):
    movie = session.get(Movie, movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    session.delete(movie)
    session.commit()
