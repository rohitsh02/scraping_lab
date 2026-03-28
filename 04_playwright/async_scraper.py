"""
Strategy: Async Playwright — parallel scraping with asyncio
Library : playwright (async), asyncio
Best for: High-throughput browser scraping where speed matters.

Optimizations shown:
  - Block images/CSS/fonts to speed up page loads
  - Shared browser, separate contexts per task
  - asyncio.Semaphore for concurrency control
"""

import asyncio
from playwright.async_api import async_playwright, Browser, BrowserContext
from rich import print
from rich.progress import Progress

URLS = [f"https://books.toscrape.com/catalogue/page-{i}.html" for i in range(1, 11)]
CONCURRENCY = 4   # max simultaneous pages


async def block_resources(route, request):
    """Abort requests for images, CSS, fonts — unnecessary for data scraping."""
    if request.resource_type in ("image", "stylesheet", "font", "media"):
        await route.abort()
    else:
        await route.continue_()


async def scrape_page(url: str, browser: Browser, sem: asyncio.Semaphore) -> list[str]:
    async with sem:
        context: BrowserContext = await browser.new_context(
            viewport={"width": 1366, "height": 768},
            locale="en-US",
        )
        page = await context.new_page()

        # Block non-essential resources
        await page.route("**/*", block_resources)

        await page.goto(url, wait_until="domcontentloaded")

        # Extract book titles via JS evaluation
        titles = await page.evaluate("""
            () => Array.from(
                document.querySelectorAll('article.product_pod h3 a')
            ).map(a => a.getAttribute('title'))
        """)

        await context.close()
        return titles


async def main():
    sem = asyncio.Semaphore(CONCURRENCY)

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)

        with Progress() as progress:
            task = progress.add_task("[cyan]Scraping pages...", total=len(URLS))

            async def scrape_and_advance(url):
                result = await scrape_page(url, browser, sem)
                progress.advance(task)
                return result

            results = await asyncio.gather(
                *[scrape_and_advance(url) for url in URLS],
                return_exceptions=True,
            )

        await browser.close()

    all_titles = []
    errors = 0
    for r in results:
        if isinstance(r, Exception):
            errors += 1
            print(f"[red]Error: {r}[/red]")
        else:
            all_titles.extend(r)

    print(f"\n[green]Scraped {len(all_titles)} titles from {len(URLS)} pages[/green]")
    if errors:
        print(f"[yellow]{errors} pages failed[/yellow]")
    print(f"Sample: {all_titles[:3]}")


if __name__ == "__main__":
    asyncio.run(main())
