"""
Strategy: CAPTCHA Handling
Libraries: playwright, requests (for 2captcha API)

Approaches (easiest → hardest target):
  1. Manual pause — for development/testing
  2. 2captcha / Anti-Captcha API — human solvers, ~$3 per 1000 CAPTCHAs
  3. Playwright Turnstile — often passable with stealth browser alone
  4. Avoid CAPTCHAs entirely — slow down requests, use residential proxies

ETHICAL NOTE:
  CAPTCHAs signal that a site actively doesn't want to be scraped.
  If you hit CAPTCHAs consistently, reconsider if scraping is appropriate.
  Check for a public API or data export first.
"""

import asyncio
import time

import requests
from rich import print


# ── 1. Manual pause (development / testing only) ─────────────────────────────
async def manual_captcha_demo():
    """
    Pause Playwright, let the human solve the CAPTCHA, then continue.
    Good for: testing authentication flows during development.
    Bad for: production (requires a human present).
    """
    from playwright.async_api import async_playwright

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=False)  # must be visible!
        page = await browser.new_page()
        await page.goto("https://quotes.toscrape.com/login")

        # Fill form normally
        await page.fill("#username", "admin")
        await page.fill("#password", "admin")

        # If a CAPTCHA appeared here, we'd pause:
        # print("[yellow]Solve the CAPTCHA in the browser, then press Enter...[/yellow]")
        # input()

        await page.click("input[type='submit']")
        await page.wait_for_load_state("networkidle")
        print(f"After login URL: {page.url}")
        await browser.close()


# ── 2. 2captcha API integration ───────────────────────────────────────────────
class TwoCaptchaSolver:
    """
    Submit a CAPTCHA to 2captcha.com for human solving.
    Cost: ~$3 per 1000 CAPTCHAs. Average solve time: 15-45 seconds.
    Get API key at: https://2captcha.com
    """

    BASE_URL = "http://2captcha.com"

    def __init__(self, api_key: str):
        self.api_key = api_key

    def solve_recaptcha_v2(self, site_key: str, page_url: str, timeout: int = 120) -> str | None:
        """
        Submit a reCAPTCHA v2 to 2captcha and poll for the solution token.
        site_key: the data-sitekey attribute from the page
        page_url: full URL of the page with the CAPTCHA
        returns: the g-recaptcha-response token to inject
        """
        # Step 1: Submit CAPTCHA
        resp = requests.post(f"{self.BASE_URL}/in.php", data={
            "key": self.api_key,
            "method": "userrecaptcha",
            "googlekey": site_key,
            "pageurl": page_url,
            "json": 1,
        })
        data = resp.json()
        if data.get("status") != 1:
            print(f"[red]2captcha submission failed: {data}[/red]")
            return None

        captcha_id = data["request"]
        print(f"[cyan]CAPTCHA submitted, ID: {captcha_id}. Waiting for solve...[/cyan]")

        # Step 2: Poll for solution (check every 5 seconds)
        deadline = time.time() + timeout
        while time.time() < deadline:
            time.sleep(5)
            result = requests.get(f"{self.BASE_URL}/res.php", params={
                "key": self.api_key,
                "action": "get",
                "id": captcha_id,
                "json": 1,
            }).json()

            if result.get("status") == 1:
                token = result["request"]
                print(f"[green]CAPTCHA solved! Token: {token[:30]}...[/green]")
                return token
            elif result.get("request") == "CAPCHA_NOT_READY":
                print("[dim]Still solving...[/dim]")
            else:
                print(f"[red]Error: {result}[/red]")
                return None

        print("[red]CAPTCHA solve timeout[/red]")
        return None

    def inject_and_submit(self, page, site_key: str, page_url: str):
        """
        Playwright helper: solve CAPTCHA via API, inject token, submit form.
        Requires sync playwright Page object.
        """
        token = self.solve_recaptcha_v2(site_key, page_url)
        if not token:
            return False

        # Inject the token into the hidden textarea
        page.evaluate(f"""
            document.getElementById('g-recaptcha-response').innerHTML = '{token}';
        """)
        return True


# ── 3. reCAPTCHA v3 score detection ──────────────────────────────────────────
def explain_recaptcha_v3():
    """
    reCAPTCHA v3 is invisible — no challenge to solve.
    It assigns a score 0.0 (bot) to 1.0 (human) based on behavior.
    Sites set their own threshold (commonly 0.5).

    To pass v3:
    - Use real browser (Playwright with stealth)
    - Interact with the page (move mouse, scroll) before the protected action
    - Use residential proxies (datacenter IPs get low scores)
    - Warm up the browser session (visit other pages first)
    """
    print("""
[bold]reCAPTCHA v3 — No visual challenge[/bold]
  Score 0.0 = definitely bot
  Score 0.5 = threshold (site-configurable)
  Score 1.0 = definitely human

[bold]How to improve your score:[/bold]
  1. Use stealth Playwright (not headless requests)
  2. Simulate mouse movements before the action
  3. Build session history (visit multiple pages)
  4. Use residential proxies
  5. Match timezone/locale to proxy location
""")


if __name__ == "__main__":
    explain_recaptcha_v3()

    print("[dim]Manual CAPTCHA demo (requires visible browser)...[/dim]")
    # asyncio.run(manual_captcha_demo())  # uncomment to run

    print("\n[cyan]2captcha integration ready — add your API key to use[/cyan]")
    print("  solver = TwoCaptchaSolver(api_key='YOUR_KEY')")
    print("  token  = solver.solve_recaptcha_v2(site_key, page_url)")
