"""
Strategy: Playwright Sync API — simplest introduction
Library : playwright (sync)
Best for: Scripts, one-off tasks, easier debugging than async.
Platforms: Any JS-heavy site that needs a real browser.

Install browsers first: uv run playwright install chromium
"""

from playwright.sync_api import sync_playwright, Page
from rich import print

URL = "https://quotes.toscrape.com"


def scrape_quotes(page: Page) -> list[dict]:
    page.goto(URL)
    page.wait_for_load_state("networkidle")   # wait until no network activity

    quotes = []
    for div in page.query_selector_all("div.quote"):
        text = div.query_selector("span.text").inner_text().strip()
        author = div.query_selector("small.author").inner_text().strip()
        tags = [t.inner_text() for t in div.query_selector_all("a.tag")]
        quotes.append({"text": text, "author": author, "tags": tags})

    return quotes


def demo_locator_api(page: Page):
    """
    Modern Playwright: locator() is preferred over query_selector().
    Locators are lazy, auto-retrying, and more reliable.
    """
    page.goto(URL)

    # Locator: find all elements matching this selector
    quote_locator = page.locator("div.quote")
    count = quote_locator.count()
    print(f"\n[cyan]Locator found {count} quotes[/cyan]")

    # Get first quote's text via locator chaining
    first_text = quote_locator.first.locator("span.text").inner_text()
    print(f"First quote: {first_text[:60]}...")


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)

        # Context = isolated browser session (separate cookies, cache, storage)
        context = browser.new_context(
            viewport={"width": 1366, "height": 768},
            locale="en-US",
            timezone_id="America/New_York",
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
            ),
        )

        page = context.new_page()

        # Take screenshot on any uncaught exception
        page.on("pageerror", lambda err: print(f"[red]Page JS error: {err}[/red]"))

        quotes = scrape_quotes(page)
        print(f"[green]Scraped {len(quotes)} quotes[/green]")
        for q in quotes[:3]:
            print(f"  {q['author']}: {q['text'][:60]}...")

        demo_locator_api(page)

        # Save full page HTML for inspection
        html = page.content()
        print(f"\n[cyan]Page HTML length: {len(html):,} chars[/cyan]")

        context.close()
        browser.close()


if __name__ == "__main__":
    main()
