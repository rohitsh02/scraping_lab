"""
Strategy 1: requests + BeautifulSoup (Static HTML)
Target : https://books.toscrape.com  (legal sandbox)
Best for: Any website that serves fully rendered HTML (no JavaScript rendering needed).
Platforms: Wikipedia, documentation sites, simple blogs, government data portals.
"""

import requests
from bs4 import BeautifulSoup
from rich import print

BASE_URL = "https://books.toscrape.com"

RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def fetch_page(url: str, session: requests.Session) -> BeautifulSoup:
    """Fetch a URL and return a BeautifulSoup object parsed with lxml."""
    resp = session.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()          # raises HTTPError for 4xx/5xx
    resp.encoding = "utf-8"          # force UTF-8 (requests guesses wrong for HTML)
    return BeautifulSoup(resp.text, "lxml")


def parse_books(soup: BeautifulSoup) -> list[dict]:
    """Extract book title, price, rating, and detail URL from a listing page."""
    books = []
    for article in soup.select("article.product_pod"):
        title = article.h3.a["title"]
        price = article.select_one("p.price_color").text.strip()
        rating_class = article.p["class"][1]          # e.g. "Three"
        rating = RATING_MAP.get(rating_class, 0)
        detail_href = article.h3.a["href"].replace("../", "")
        detail_url = f"{BASE_URL}/{detail_href}"

        books.append({
            "title": title,
            "price": price,
            "rating": rating,
            "url": detail_url,
        })
    return books


def main():
    # requests.Session reuses the TCP connection — faster for multiple requests
    with requests.Session() as session:
        soup = fetch_page(BASE_URL, session)
        books = parse_books(soup)

    print(f"[green]Scraped {len(books)} books from page 1[/green]")
    for book in books[:5]:
        print(book)


if __name__ == "__main__":
    main()
