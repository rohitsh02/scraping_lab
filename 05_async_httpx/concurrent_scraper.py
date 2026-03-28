"""
Strategy: Async mass-scraping with httpx + asyncio
Library : httpx, asyncio, BeautifulSoup
Best for: Scraping hundreds of URLs quickly — wall-clock speedup vs sequential.

Comparison: Sequential vs async on 20 book category pages.
"""

import asyncio
import time

import httpx
from bs4 import BeautifulSoup
from rich import print
from rich.progress import Progress

BASE_URL = "https://books.toscrape.com/catalogue/category/books"
# 50 category sub-pages on books.toscrape.com
CATEGORY_URLS = [
    f"https://books.toscrape.com/catalogue/page-{i}.html" for i in range(1, 21)
]

HEADERS = {"User-Agent": "Mozilla/5.0 Chrome/124.0"}
CONCURRENCY = 10   # max simultaneous requests


def parse_titles(html: str) -> list[str]:
    soup = BeautifulSoup(html, "lxml")
    return [a["title"] for a in soup.select("article.product_pod h3 a")]


# ── Sequential (baseline) ─────────────────────────────────────────────────────
def scrape_sequential(urls: list[str]) -> list[str]:
    all_titles = []
    with httpx.Client(timeout=15, headers=HEADERS) as client:
        for url in urls:
            resp = client.get(url)
            resp.raise_for_status()
            all_titles.extend(parse_titles(resp.text))
    return all_titles


# ── Async concurrent ──────────────────────────────────────────────────────────
async def fetch_one(
    url: str,
    client: httpx.AsyncClient,
    semaphore: asyncio.Semaphore,
    progress,
    task_id,
) -> list[str]:
    async with semaphore:
        resp = await client.get(url)
        resp.raise_for_status()
        titles = parse_titles(resp.text)
        progress.advance(task_id)
        return titles


async def scrape_async(urls: list[str]) -> list[str]:
    semaphore = asyncio.Semaphore(CONCURRENCY)

    async with httpx.AsyncClient(timeout=15, headers=HEADERS) as client:
        with Progress() as progress:
            task = progress.add_task("[cyan]Fetching pages...", total=len(urls))
            tasks = [fetch_one(url, client, semaphore, progress, task) for url in urls]
            results = await asyncio.gather(*tasks, return_exceptions=True)

    all_titles = []
    for r in results:
        if isinstance(r, Exception):
            print(f"[red]Error: {r}[/red]")
        else:
            all_titles.extend(r)
    return all_titles


def main():
    urls = CATEGORY_URLS

    print(f"[yellow]Scraping {len(urls)} pages sequentially...[/yellow]")
    t0 = time.perf_counter()
    seq_titles = scrape_sequential(urls)
    seq_time = time.perf_counter() - t0

    print(f"\n[yellow]Scraping {len(urls)} pages async (concurrency={CONCURRENCY})...[/yellow]")
    t0 = time.perf_counter()
    async_titles = asyncio.run(scrape_async(urls))
    async_time = time.perf_counter() - t0

    print(f"\n[bold]Results[/bold]")
    print(f"  Sequential : {seq_time:.2f}s  → {len(seq_titles)} titles")
    print(f"  Async      : {async_time:.2f}s  → {len(async_titles)} titles")
    speedup = seq_time / async_time if async_time > 0 else 0
    print(f"  Speedup    : [green]{speedup:.1f}x faster[/green]")


if __name__ == "__main__":
    main()
