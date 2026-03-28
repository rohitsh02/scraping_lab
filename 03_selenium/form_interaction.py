"""
Strategy: Full Form Interaction with Selenium
Library : selenium
Target  : https://quotes.toscrape.com/login

Covers: find elements, send_keys, dropdowns, waits, screenshots on failure.
"""

import time
from pathlib import Path

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from rich import print

from driver_setup import ManagedDriver

LOGIN_URL = "https://quotes.toscrape.com/login"


def login_and_scrape(driver) -> list[dict]:
    driver.get(LOGIN_URL)

    # ── 1. Wait for form to be visible ────────────────────────────────────────
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "username"))
    )

    # ── 2. Fill in form fields ─────────────────────────────────────────────────
    # Find by ID
    username_field = driver.find_element(By.ID, "username")
    password_field = driver.find_element(By.ID, "password")

    username_field.clear()
    username_field.send_keys("admin")

    password_field.clear()
    password_field.send_keys("admin")

    # ── 3. Submit via button click ─────────────────────────────────────────────
    submit_btn = driver.find_element(By.CSS_SELECTOR, "input[type='submit']")

    # Use ActionChains for human-like interaction
    actions = ActionChains(driver)
    actions.move_to_element(submit_btn).click().perform()

    # ── 4. Wait for redirect after login ──────────────────────────────────────
    try:
        WebDriverWait(driver, 10).until(EC.url_changes(LOGIN_URL))
        print(f"[green]Login successful! Now at: {driver.current_url}[/green]")
    except TimeoutException:
        # Take a screenshot for debugging
        screenshot_path = Path("login_failure.png")
        driver.save_screenshot(str(screenshot_path))
        print(f"[red]Login may have failed — screenshot saved: {screenshot_path}[/red]")

    # ── 5. Scrape quotes ───────────────────────────────────────────────────────
    quotes = []
    for div in driver.find_elements(By.CSS_SELECTOR, "div.quote"):
        try:
            text = div.find_element(By.CSS_SELECTOR, "span.text").text.strip()
            author = div.find_element(By.CSS_SELECTOR, "small.author").text.strip()
            quotes.append({"text": text, "author": author})
        except NoSuchElementException:
            continue

    return quotes


def main():
    with ManagedDriver(headless=True, stealth=True) as driver:
        quotes = login_and_scrape(driver)

    print(f"\n[green]Scraped {len(quotes)} quotes after login[/green]")
    for q in quotes[:3]:
        print(f"  {q['author']}: {q['text'][:70]}...")


if __name__ == "__main__":
    main()
