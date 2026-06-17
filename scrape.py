import sys
import time
from datetime import datetime

import httpx
from bs4 import BeautifulSoup
from sqlmodel import Session, select

from app.database import engine
from app.models import Movie, ScraperMeta

BASE_URL = "https://books.toscrape.com"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}
RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
MAX_PAGES = 3  # 3 pages = 60 books; set to 50 to scrape all 1000


def fetch_page(client: httpx.Client, url: str) -> BeautifulSoup | None:
    try:
        resp = client.get(url, timeout=15)
        resp.raise_for_status()
        return BeautifulSoup(resp.text, "html.parser")
    except Exception as e:
        print(f"[ERROR] Failed to fetch {url}: {e}", file=sys.stderr)
        return None


def parse_listing_page(soup: BeautifulSoup) -> list[dict]:
    """Extract title, thumbnail, rating, source_url from one listing page."""
    items = []
    for article in soup.select("article.product_pod"):
        try:
            a_tag = article.select_one("h3 > a")
            if not a_tag:
                continue

            title = a_tag.get("title", "").strip()
            relative_url = a_tag.get("href", "")

            # Resolve relative URL to absolute
            # On listing pages, href = "catalogue/some-book_123/index.html"
            if relative_url.startswith("catalogue/"):
                source_url = f"{BASE_URL}/{relative_url}"
            else:
                # On paginated pages, href = "../catalogue/..." strip leading ../
                clean = relative_url.lstrip("./")
                source_url = f"{BASE_URL}/catalogue/{clean}"

            # Thumbnail — src is relative like ../media/cache/xx/yy/zz.jpg
            img = article.select_one("img.thumbnail")
            thumbnail_url = None
            if img:
                src = img.get("src", "")
                # Normalise: strip leading ../ and prepend BASE_URL
                clean_src = src.replace("../", "").lstrip("./")
                thumbnail_url = f"{BASE_URL}/{clean_src}"

            # Star rating: <p class="star-rating Three"> — second class is the word
            release_year = None
            star_p = article.select_one("p.star-rating")
            if star_p:
                classes = star_p.get("class", [])
                for cls in classes:
                    if cls in RATING_MAP:
                        release_year = RATING_MAP[cls]
                        break

            items.append({
                "title": title,
                "source_url": source_url,
                "thumbnail_url": thumbnail_url,
                "release_year": release_year,
                "genres": None,  # filled in phase 2
            })
        except Exception as e:
            print(f"[WARN] Skipping article: {e}", file=sys.stderr)
    return items


def fetch_genre(client: httpx.Client, source_url: str) -> str | None:
    """Fetch detail page and extract genre from breadcrumb (3rd item = category)."""
    soup = fetch_page(client, source_url)
    if not soup:
        return None
    try:
        crumbs = soup.select("ul.breadcrumb li")
        # Structure: Home > Books > {Genre} > {Title}
        if len(crumbs) >= 3:
            return crumbs[2].get_text(strip=True)
    except Exception as e:
        print(f"[WARN] Genre parse error for {source_url}: {e}", file=sys.stderr)
    return None


def main():
    all_books: list[dict] = []
    page = 1

    with httpx.Client(headers=HEADERS, follow_redirects=True) as client:
        # PHASE 1: Collect books from listing pages
        while page <= MAX_PAGES:
            url = f"{BASE_URL}/catalogue/page-{page}.html"
            print(f"[INFO] Fetching listing page {page}: {url}")
            soup = fetch_page(client, url)
            if not soup:
                break

            books = parse_listing_page(soup)
            if not books:
                print("[INFO] No items found, stopping pagination.")
                break

            all_books.extend(books)
            print(f"[INFO] Page {page}: {len(books)} books collected.")

            # Stop if no next page
            if not soup.select_one("li.next"):
                break
            page += 1
            time.sleep(0.3)

        print(f"\n[INFO] Total collected: {len(all_books)} books.")

        # PHASE 2: Fetch genre for each book from its detail page
        print("[INFO] Fetching genres from detail pages...")
        for i, book in enumerate(all_books, 1):
            try:
                book["genres"] = fetch_genre(client, book["source_url"])
                if i % 10 == 0:
                    print(f"[INFO] Fetched genres for {i}/{len(all_books)} books...")
                time.sleep(0.2)
            except Exception as e:
                print(f"[WARN] Genre failed for '{book['title']}': {e}", file=sys.stderr)

    # PHASE 3: Insert new books, skip existing ones (dedup via source_url)
    inserted = 0
    with Session(engine) as session:
        for book_data in all_books:
            existing = session.exec(
                select(Movie).where(Movie.source_url == book_data["source_url"])
            ).first()
            if existing:
                continue

            movie = Movie(**book_data)
            session.add(movie)
            try:
                session.commit()
                print(f"[NEW] Scraped: {book_data['title']}")
                inserted += 1
            except Exception as e:
                session.rollback()
                print(f"[WARN] Insert failed for '{book_data['title']}': {e}", file=sys.stderr)

        # Update scraper metadata
        meta = session.exec(select(ScraperMeta)).first()
        if meta:
            meta.last_scraped_at = datetime.utcnow()
        else:
            meta = ScraperMeta(last_scraped_at=datetime.utcnow())
        session.add(meta)
        session.commit()

    print(f"\nDone. {inserted} new books inserted.")


if __name__ == "__main__":
    main()
