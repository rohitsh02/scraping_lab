"""
Strategy: Async scraping with aiohttp
Library : aiohttp, asyncio, BeautifulSoup
Compare : aiohttp vs httpx — both async, different API style.

aiohttp advantage: more mature, larger ecosystem, fine-grained connector control.
httpx advantage  : requests-compatible API, HTTP/2 support, sync + async in one lib.
"""

import asyncio
import time

import aiohttp
from bs4 import BeautifulSoup
from rich import print

URLS = [f"https://books.toscrape.com/catalogue/page-{i}.html" for i in range(1, 11)]
CONCURRENCY = 10
HEADERS = {"User-Agent": "Mozilla/5.0 Chrome/124.0"}


def parse_titles(html: str) -> list[str]:
    soup = BeautifulSoup(html, "lxml")
    return [a["title"] for a in soup.select("article.product_pod h3 a")]


# ── Using asyncio.gather (all at once, ordered results) ───────────────────────
async def fetch_gather(urls: list[str]) -> list[list[str]]:
    """Fetch all URLs concurrently, return results in order."""
    timeout = aiohttp.ClientTimeout(total=15)
    connector = aiohttp.TCPConnector(limit=CONCURRENCY)

    async with aiohttp.ClientSession(
        headers=HEADERS,
        timeout=timeout,
        connector=connector,
    ) as session:

        async def fetch_one(url: str) -> list[str]:
            async with session.get(url) as resp:
                resp.raise_for_status()
                html = await resp.text()
                return parse_titles(html)

        return await asyncio.gather(*[fetch_one(u) for u in urls])


# ── Using asyncio.as_completed (process results as they arrive) ───────────────
async def fetch_as_completed(urls: list[str]) -> list[str]:
    """Process each page as soon as it finishes — first-come-first-served."""
    timeout = aiohttp.ClientTimeout(total=15)
    all_titles = []

    async with aiohttp.ClientSession(headers=HEADERS, timeout=timeout) as session:
        async def fetch_one(url: str) -> list[str]:
            async with session.get(url) as resp:
                resp.raise_for_status()
                return parse_titles(await resp.text())

        coros = [fetch_one(u) for u in urls]
        for coro in asyncio.as_completed(coros):
            try:
                titles = await coro
                all_titles.extend(titles)
                print(f"[green]Got {len(titles)} titles (running total: {len(all_titles)})[/green]")
            except Exception as e:
                print(f"[red]Error: {e}[/red]")

    return all_titles


def main():
    print("[cyan]── gather() — ordered results ──[/cyan]")
    t0 = time.perf_counter()
    results = asyncio.run(fetch_gather(URLS))
    flat = [t for page in results for t in page]
    print(f"gather()       : {time.perf_counter()-t0:.2f}s, {len(flat)} titles\n")

    print("[cyan]── as_completed() — process on arrival ──[/cyan]")
    t0 = time.perf_counter()
    titles = asyncio.run(fetch_as_completed(URLS))
    print(f"\nas_completed() : {time.perf_counter()-t0:.2f}s, {len(titles)} titles")


if __name__ == "__main__":
    main()
