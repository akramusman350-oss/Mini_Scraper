# Movie Scraper API

A mini book scraper and REST API. Scrapes [books.toscrape.com](https://books.toscrape.com)
(a public scraping sandbox), stores results in PostgreSQL, and exposes a JWT-authenticated FastAPI backend.

## Tech Stack

- **FastAPI** — REST API framework
- **SQLModel + PostgreSQL** — ORM and database
- **Alembic** — database migrations
- **python-jose + bcrypt** — JWT authentication
- **httpx + BeautifulSoup4** — web scraping
- **uv** — dependency management

---

## Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/getting-started/installation/) installed
- PostgreSQL running **or** Docker + Docker Compose

---

## Option A: Local Setup

### 1. Clone and configure

    git clone <your-repo-url>
    cd movie-scraper
    cp .env.example .env

Edit `.env` — set `DATABASE_URL` to your local PostgreSQL instance.
Create the database:

    createdb movies_db

### 2. Install dependencies

    uv sync

### 3. Run migrations

    uv run alembic upgrade head

### 4. Scrape data

    uv run scrape.py

### 5. Start the API

    uv run uvicorn app.main:app --reload

API: http://localhost:8000
Docs: http://localhost:8000/docs

---

## Option B: Docker (one command)

    cp .env.example .env
    docker-compose up --build

Starts PostgreSQL, runs migrations, and starts the API automatically.

To scrape inside Docker:

    docker-compose exec api uv run scrape.py

---

## API Usage

### POST /auth/login — Get JWT token

    curl -X POST http://localhost:8000/auth/login \
      -H "Content-Type: application/json" \
      -d '{"username": "admin", "password": "secret"}'

Response: `{"access_token": "eyJ...", "token_type": "bearer"}`

### GET /movies — List (paginated)

    curl "http://localhost:8000/movies?page=1&limit=10" \
      -H "Authorization: Bearer <your_token>"

### GET /movies/{id} — Single item

    curl http://localhost:8000/movies/1 \
      -H "Authorization: Bearer <your_token>"

### PATCH /movies/{id} — Update title or genre

    curl -X PATCH http://localhost:8000/movies/1 \
      -H "Authorization: Bearer <your_token>" \
      -H "Content-Type: application/json" \
      -d '{"title": "New Title", "genres": "Fiction"}'

### DELETE /movies/{id} — Delete (returns 204)

    curl -X DELETE http://localhost:8000/movies/1 \
      -H "Authorization: Bearer <your_token>"

### GET /health — Status + last scrape time (no auth)

    curl http://localhost:8000/health

---

## Default Credentials

| Field    | Value    |
|----------|----------|
| Username | `admin`  |
| Password | `secret` |

Change `DEMO_USERNAME` and `DEMO_PASSWORD` in `.env` before deploying.
