"""
Platform Strategy: JavaScript-Heavy SPAs
Target : https://quotes.toscrape.com/scroll (JS-rendered)
Real    : React/Vue/Angular apps — LinkedIn, Airbnb, Booking.com, etc.

COST COMPARISON (choose the cheapest that works):
  1. Embedded JSON in <script> tag  → requests only, fastest
  2. Hidden XHR/fetch API           → Playwright network intercept, fast
  3. Full browser render            → Playwright wait for render, slowest

DECISION TREE:
  → Check page source: is data in window.__INITIAL_STATE__ or similar?
      YES → use regex to extract embedded JSON (no browser needed)
  → Open DevTools Network tab: is there an XHR/fetch call returning JSON?
      YES → replicate that API call with requests (no browser needed)
  → Content only appears after scrolling/clicking?
      → Use Playwright with scroll simulation
"""

import asyncio
import json
import re
import time

import requests
from bs4 import BeautifulSoup
from rich import print
from rich.panel import Panel

HEADERS = {"User-Agent": "Mozilla/5.0 Chrome/124.0"}


# ── Strategy 1: Extract embedded JSON from <script> ──────────────────────────
def strategy_embedded_json(url: str) -> dict | None:
    """
    Many frameworks (Next.js, Nuxt, Gatsby) embed all page data as JSON
    in a <script> tag on first load for SSR/hydration.

    Common patterns to look for:
      window.__NEXT_DATA__ = {...}
      window.__INITIAL_STATE__ = {...}
      window.__PRELOADED_STATE__ = {...}
      <script id="__NEXT_DATA__" type="application/json">{...}</script>
    """
    resp = requests.get(url, headers=HEADERS, timeout=15)
    html = resp.text

    # Pattern 1: Next.js data
    script_tag = re.search(
        r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
        html, re.DOTALL
    )
    if script_tag:
        return json.loads(script_tag.group(1))

    # Pattern 2: window variable assignment
    for var_name in ["__INITIAL_STATE__", "__PRELOADED_STATE__", "__APP_STATE__"]:
        match = re.search(
            rf'window\.{var_name}\s*=\s*(\{{.*?\}})\s*;',
            html, re.DOTALL
        )
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass

    return None


# ── Strategy 2: Playwright — wait for JS render ───────────────────────────────
async def strategy_playwright_render(url: str) -> list[dict]:
    """
    Use Playwright to fully render a JS page, then extract content.
    Use only when strategies 1 and 2 fail — it's the slowest option.
    """
    from playwright.async_api import async_playwright

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        page = await browser.new_page()

        # Block images/CSS to speed up loading
        await page.route("**/*.{png,jpg,jpeg,gif,svg,css,woff,woff2}", lambda r: r.abort())

        await page.goto(url, wait_until="networkidle")

        # Infinite scroll: keep scrolling until no new content
        prev_count = 0
        for _ in range(10):   # max 10 scroll iterations
            count = await page.locator("div.quote").count()
            if count == prev_count:
                break
            prev_count = count
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await asyncio.sleep(1.5)

        quotes = []
        for div in await page.query_selector_all("div.quote"):
            text = await (await div.query_selector("span.text")).inner_text()
            author = await (await div.query_selector("small.author")).inner_text()
            quotes.append({"text": text.strip(), "author": author.strip()})

        await browser.close()
        return quotes


def main():
    print(Panel("[bold]JavaScript-Heavy Site Strategy Demo[/bold]"))

    # Strategy 1: Try embedded JSON first (won't find one on this site, but shows the pattern)
    print("\n[cyan]Strategy 1: Check for embedded JSON[/cyan]")
    data = strategy_embedded_json("https://quotes.toscrape.com")
    if data:
        print(f"[green]Found embedded JSON! Keys: {list(data.keys())}[/green]")
    else:
        print("[yellow]No embedded JSON found → fall back to browser[/yellow]")

    # Strategy 2: Full render with Playwright (infinite scroll site)
    print("\n[cyan]Strategy 2: Playwright full render (infinite scroll)[/cyan]")
    t0 = time.perf_counter()
    quotes = asyncio.run(strategy_playwright_render("https://quotes.toscrape.com/scroll"))
    elapsed = time.perf_counter() - t0
    print(f"[green]Scraped {len(quotes)} quotes in {elapsed:.1f}s[/green]")
    for q in quotes[:3]:
        print(f"  {q['author']}: {q['text'][:60]}...")


if __name__ == "__main__":
    main()
