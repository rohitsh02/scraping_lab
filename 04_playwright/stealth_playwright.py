"""
Strategy: Deep browser fingerprint evasion with Playwright
Library : playwright (async)
Best for: Sites with advanced fingerprinting (Cloudflare, PerimeterX, Akamai Bot Manager).

Techniques:
  - patch navigator.webdriver, plugins, languages, chrome object
  - Canvas fingerprint noise injection
  - WebGL renderer spoofing
  - Realistic screen/window dimensions
  - Human-like typing with random delays
"""

import asyncio
import random
import string

from playwright.async_api import async_playwright, Page
from rich import print

# ── Stealth JS injected before every page load ────────────────────────────────
STEALTH_SCRIPT = """
// 1. Remove navigator.webdriver
Object.defineProperty(navigator, 'webdriver', { get: () => undefined });

// 2. Fake plugins array (real Chrome has plugins)
Object.defineProperty(navigator, 'plugins', {
    get: () => [
        { name: 'Chrome PDF Plugin',  filename: 'internal-pdf-viewer' },
        { name: 'Chrome PDF Viewer',  filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai' },
        { name: 'Native Client',      filename: 'internal-nacl-plugin' },
    ]
});

// 3. Realistic languages
Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'] });

// 4. window.chrome object (missing in headless Chrome)
window.chrome = {
    runtime: {},
    loadTimes: function() {},
    csi: function() {},
    app: {}
};

// 5. Canvas fingerprint noise — add tiny random noise to each pixel
const origToDataURL = HTMLCanvasElement.prototype.toDataURL;
HTMLCanvasElement.prototype.toDataURL = function(type) {
    const ctx = this.getContext('2d');
    if (ctx) {
        const imageData = ctx.getImageData(0, 0, this.width, this.height);
        for (let i = 0; i < imageData.data.length; i += 4) {
            imageData.data[i]     += Math.floor(Math.random() * 2);
            imageData.data[i + 1] += Math.floor(Math.random() * 2);
            imageData.data[i + 2] += Math.floor(Math.random() * 2);
        }
        ctx.putImageData(imageData, 0, 0);
    }
    return origToDataURL.apply(this, arguments);
};

// 6. WebGL renderer spoofing
const getParameter = WebGLRenderingContext.prototype.getParameter;
WebGLRenderingContext.prototype.getParameter = function(parameter) {
    if (parameter === 37445) return 'Intel Inc.';
    if (parameter === 37446) return 'Intel Iris OpenGL Engine';
    return getParameter.call(this, parameter);
};

// 7. Fix permissions API (headless Chrome returns inconsistent values)
const originalQuery = window.navigator.permissions.query;
window.navigator.permissions.query = (parameters) => (
    parameters.name === 'notifications'
        ? Promise.resolve({ state: Notification.permission })
        : originalQuery(parameters)
);
"""


async def human_type(page: Page, selector: str, text: str):
    """Type text character by character with random delays — mimics human input."""
    await page.click(selector)
    for char in text:
        await page.keyboard.type(char, delay=random.randint(50, 150))
        # Occasional longer pause (thinking)
        if random.random() < 0.1:
            await asyncio.sleep(random.uniform(0.2, 0.5))


async def human_scroll(page: Page, steps: int = 5):
    """Scroll down in small increments with random pauses."""
    for _ in range(steps):
        delta = random.randint(80, 250)
        await page.mouse.wheel(0, delta)
        await asyncio.sleep(random.uniform(0.1, 0.4))


async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-blink-features=AutomationControlled",
                "--disable-infobars",
            ],
        )

        context = await browser.new_context(
            viewport={"width": 1366, "height": 768},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            locale="en-US",
            timezone_id="America/New_York",
            # Geolocation (optional — match your proxy's location)
            # geolocation={"longitude": -74.006, "latitude": 40.7128},
        )

        # Inject stealth JS before every page navigation
        await context.add_init_script(STEALTH_SCRIPT)

        page = await context.new_page()

        # Test: visit a fingerprint detection page
        await page.goto("https://httpbin.org/headers", wait_until="domcontentloaded")

        # Verify detection signals
        signals = await page.evaluate("""() => ({
            webdriver:     navigator.webdriver,
            plugins_count: navigator.plugins.length,
            languages:     navigator.languages,
            chrome_exists: typeof window.chrome !== 'undefined',
        })""")

        print("[bold]Fingerprint check results:[/bold]")
        for k, v in signals.items():
            print(f"  {k}: [green]{v}[/green]")

        # Demo human-like form interaction
        await page.goto("https://quotes.toscrape.com/login")
        await human_type(page, "#username", "admin")
        await human_type(page, "#password", "admin")
        await human_scroll(page, steps=3)

        await context.close()
        await browser.close()

    print("\n[green]Stealth Playwright demo complete.[/green]")


if __name__ == "__main__":
    asyncio.run(main())
