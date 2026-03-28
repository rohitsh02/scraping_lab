"""
Strategy: Network Interception — API-first via browser
Library : playwright (async)
Best for: SPAs that load data via XHR/fetch. Grab the JSON directly — much faster
          than parsing rendered HTML.

Platforms: Airbnb, Booking.com, LinkedIn, any React/Angular/Vue app.

HOW IT WORKS:
  1. Register a response handler before navigation
  2. Navigate to the page — browser makes XHR calls
  3. Intercept the XHR response JSON
  4. Parse it directly — no need to parse HTML at all
"""

import asyncio
import json

from playwright.async_api import async_playwright, Response
from rich import print

# Hacker News uses a public Firebase API — perfect interception demo
HN_API_URL = "https://hacker-news.firebaseio.com/v0/topstories.json"
HN_ITEM_URL = "https://hacker-news.firebaseio.com"


async def intercept_demo():
    """
    Demo 1: Intercept a known API endpoint.
    Instead of scraping the HN HTML, grab the JSON API directly.
    """
    print("[cyan]── Demo 1: Direct API interception ──[/cyan]")

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        intercepted_data = []

        async def handle_response(response: Response):
            """Called for every network response the page receives."""
            if "hacker-news.firebaseio.com" in response.url:
                try:
                    data = await response.json()
                    intercepted_data.append({"url": response.url, "data": data})
                    print(f"  [green]Intercepted: {response.url}[/green]")
                except Exception:
                    pass

        page.on("response", handle_response)

        # Navigate to HN — this triggers XHR calls we intercept
        await page.goto("https://news.ycombinator.com", wait_until="networkidle")
        # Also directly hit the API
        await page.goto(HN_API_URL)
        await page.wait_for_load_state("networkidle")

        await context.close()
        await browser.close()

    print(f"Intercepted {len(intercepted_data)} API responses")
    return intercepted_data


async def wait_for_specific_response():
    """
    Demo 2: Wait for a specific URL pattern before continuing.
    Useful when you need to trigger an action and wait for the resulting API call.
    """
    print("\n[cyan]── Demo 2: Wait for specific network response ──[/cyan]")

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        page = await browser.new_page()

        # page.expect_response() pauses until a matching response arrives
        async with page.expect_response(
            lambda r: "topstories" in r.url and r.status == 200
        ) as response_info:
            await page.goto("https://news.ycombinator.com")

        response = await response_info.value
        data = await response.json()
        print(f"Caught response: {response.url}")
        print(f"Top story IDs (first 5): {data[:5] if isinstance(data, list) else data}")

        await browser.close()


async def block_and_modify():
    """
    Demo 3: Block or modify outgoing requests.
    Use case: block tracking/analytics, inject custom headers, modify payloads.
    """
    print("\n[cyan]── Demo 3: Block/modify requests ──[/cyan]")

    blocked = []

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        page = await browser.new_page()

        async def route_handler(route, request):
            # Block analytics and tracking
            if any(t in request.url for t in ["google-analytics", "analytics", "tracking"]):
                blocked.append(request.url)
                await route.abort()
            # Block images to speed up loading
            elif request.resource_type == "image":
                await route.abort()
            else:
                await route.continue_()

        await page.route("**/*", route_handler)
        await page.goto("https://quotes.toscrape.com", wait_until="domcontentloaded")

        titles = await page.locator("div.quote span.text").all_inner_texts()
        await browser.close()

    print(f"Blocked {len(blocked)} tracking/analytics requests")
    print(f"Extracted {len(titles)} quotes")


if __name__ == "__main__":
    asyncio.run(intercept_demo())
    asyncio.run(wait_for_specific_response())
    asyncio.run(block_and_modify())
