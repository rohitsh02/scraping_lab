"""
Strategy: Scraping JavaScript-rendered / Infinite Scroll pages
Library : selenium
Target  : https://quotes.toscrape.com/scroll  (infinite scroll demo)
Platforms: Twitter feeds, Instagram, LinkedIn posts, any infinite scroll page.

Technique: Scroll to bottom → wait for new content → repeat until no new items.
"""

import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from rich import print

from driver_setup import ManagedDriver

URL = "https://quotes.toscrape.com/scroll"


def scroll_and_collect(driver) -> list[dict]:
    """
    Scroll to the bottom of the page repeatedly.
    Stop when scrolling no longer loads new quotes.
    """
    driver.get(URL)

    # Wait until at least one quote is visible
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "div.quote"))
    )

    quotes = []
    previous_count = 0

    while True:
        # Collect currently visible quotes
        elements = driver.find_elements(By.CSS_SELECTOR, "div.quote")
        current_count = len(elements)

        if current_count == previous_count:
            # No new content loaded — we've reached the end
            print(f"[green]No more content. Total quotes: {current_count}[/green]")
            break

        previous_count = current_count
        print(f"[cyan]Loaded {current_count} quotes so far...[/cyan]")

        # Extract data from all visible quote elements
        quotes = []
        for el in elements:
            try:
                text = el.find_element(By.CSS_SELECTOR, "span.text").text.strip()
                author = el.find_element(By.CSS_SELECTOR, "small.author").text.strip()
                tags = [t.text for t in el.find_elements(By.CSS_SELECTOR, "a.tag")]
                quotes.append({"text": text, "author": author, "tags": tags})
            except Exception:
                continue

        # Scroll to bottom to trigger loading more content
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1.5)   # wait for new content to load

    return quotes


def main():
    with ManagedDriver(headless=True) as driver:
        quotes = scroll_and_collect(driver)

    print(f"\n[bold]Scraped {len(quotes)} quotes via infinite scroll[/bold]")
    for q in quotes[:3]:
        print(f"  {q['author']}: {q['text'][:60]}...")


if __name__ == "__main__":
    main()
