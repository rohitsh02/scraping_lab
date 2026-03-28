"""
Strategy: Bot-detection bypass with undetected-chromedriver
Library : undetected-chromedriver (uc)
Best for: Sites using Cloudflare Bot Management, PerimeterX, DataDome.
Platforms: Ticketing sites, airline booking, financial data portals.

WHY undetected-chromedriver:
  Regular Selenium sets navigator.webdriver = true, uses standard Chrome flags
  that fingerprinting scripts detect. undetected-chromedriver patches the binary,
  removes automation flags, and behaves exactly like a real user's Chrome.

NOTE: headless=False is recommended — many detection systems specifically
      flag headless Chrome by checking window properties and timing.
"""

import time
import random

import undetected_chromedriver as uc
from rich import print

TEST_URL = "https://httpbin.org/headers"


def check_detection_signals(driver) -> dict:
    """Run JS checks that anti-bot scripts typically use."""
    return {
        "webdriver":      driver.execute_script("return navigator.webdriver"),
        "plugins_count":  driver.execute_script("return navigator.plugins.length"),
        "languages":      driver.execute_script("return navigator.languages"),
        "chrome_object":  driver.execute_script("return typeof window.chrome !== 'undefined'"),
        "permissions_api": driver.execute_script(
            "return navigator.permissions !== undefined"
        ),
    }


def human_like_scroll(driver, times: int = 3):
    """Simulate human scrolling with random increments and pauses."""
    for _ in range(times):
        scroll_by = random.randint(200, 500)
        driver.execute_script(f"window.scrollBy(0, {scroll_by});")
        time.sleep(random.uniform(0.3, 0.8))
    # Scroll back up
    driver.execute_script("window.scrollTo(0, 0);")


def main():
    print("[cyan]Launching undetected Chrome...[/cyan]")

    options = uc.ChromeOptions()
    options.add_argument("--window-size=1366,768")
    options.add_argument("--lang=en-US")
    # headless=False for maximum stealth; set True only if environment has no display
    driver = uc.Chrome(options=options, headless=False, version_main=None)

    try:
        driver.get(TEST_URL)
        time.sleep(2)   # let page fully load

        print("\n[bold]Detection signal checks:[/bold]")
        signals = check_detection_signals(driver)
        for k, v in signals.items():
            status = "[green]PASS[/green]" if v not in (True, 0) else "[yellow]REVIEW[/yellow]"
            print(f"  {k:25s}: {v}  {status}")

        print(f"\n[bold]Headers seen by server:[/bold]")
        import json
        page_source = driver.find_element("tag name", "pre").text
        headers = json.loads(page_source).get("headers", {})
        for k, v in headers.items():
            print(f"  {k}: [green]{v}[/green]")

        human_like_scroll(driver)

    finally:
        driver.quit()
        print("\n[green]Browser closed.[/green]")


if __name__ == "__main__":
    main()
