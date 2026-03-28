"""
Strategy: Handling Pagination with requests + BeautifulSoup
Target : https://books.toscrape.com  (50 pages)
Pattern : Detect "next" button → follow URL → repeat until none.
"""

import time
import random

import requests
from bs4 import BeautifulSoup
from tenacity import retry, wait_random_exponential, stop_after_attempt, retry_if_exception_type
from rich.progress import track
from rich import print

BASE_URL = "https://books.toscrape.com/catalogue/"
START_URL = "https://books.toscrape.com/catalogue/page-1.html"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
    )
}

RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


@retry(
    retry=retry_if_exception_type((requests.Timeout, requests.ConnectionError)),
    wait=wait_random_exponential(multiplier=1, min=2, max=20),
    stop=stop_after_attempt(4),
)
def fetch(url: str, session: requests.Session) -> BeautifulSoup:
    resp = session.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    return BeautifulSoup(resp.text, "lxml")


def parse_books(soup: BeautifulSoup) -> list[dict]:
    books = []
    for article in soup.select("article.product_pod"):
        href = article.h3.a["href"].lstrip("../")
        books.append({
            "title": article.h3.a["title"],
            "price": article.select_one("p.price_color").text.strip(),
            "rating": RATING_MAP.get(article.p["class"][1], 0),
            "url": BASE_URL + href,
        })
    return books


def get_next_url(soup: BeautifulSoup) -> str | None:
    """Return the absolute URL of the next page, or None if on the last page."""
    next_btn = soup.select_one("li.next > a")
    if next_btn:
        return BASE_URL + next_btn["href"]
    return None


def scrape_all_pages() -> list[dict]:
    all_books = []
    current_url = START_URL

    with requests.Session() as session:
        page_num = 1
        while current_url:
            print(f"[cyan]Scraping page {page_num}: {current_url}[/cyan]")
            soup = fetch(current_url, session)
            all_books.extend(parse_books(soup))
            current_url = get_next_url(soup)
            page_num += 1
            time.sleep(random.uniform(0.5, 1.5))   # polite delay

    return all_books


def main():
    books = scrape_all_pages()
    print(f"\n[green]Total books scraped: {len(books)}[/green]")
    print(f"Sample: {books[0]}")


if __name__ == "__main__":
    main()
