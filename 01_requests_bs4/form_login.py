"""
Strategy: Session-based Login Scraping
Target : https://quotes.toscrape.com/login
Shows  : CSRF token extraction → POST login → scrape authenticated content.
Platforms: Any site with form-based login (forums, portals, dashboards).
"""

import requests
from bs4 import BeautifulSoup
from rich import print

LOGIN_URL = "https://quotes.toscrape.com/login"
QUOTES_URL = "https://quotes.toscrape.com/"

CREDENTIALS = {
    "username": "admin",
    "password": "admin",
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
    ),
    "Referer": LOGIN_URL,
}


def extract_csrf_token(soup: BeautifulSoup) -> str:
    """Pull the hidden CSRF token from the login form."""
    token_input = soup.find("input", {"name": "csrf_token"})
    if not token_input:
        raise ValueError("CSRF token input not found on login page")
    return token_input["value"]


def login(session: requests.Session) -> bool:
    """
    1. GET login page → extract CSRF token
    2. POST credentials + CSRF token
    3. Return True if login succeeded
    """
    # Step 1: GET the login page
    resp = session.get(LOGIN_URL, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")
    csrf_token = extract_csrf_token(soup)
    print(f"[cyan]CSRF token: {csrf_token[:20]}...[/cyan]")

    # Step 2: POST credentials
    payload = {
        "csrf_token": csrf_token,
        "username": CREDENTIALS["username"],
        "password": CREDENTIALS["password"],
    }
    resp = session.post(LOGIN_URL, data=payload, headers=HEADERS, timeout=15)
    resp.raise_for_status()

    # Step 3: Check if logged in (redirected away from /login)
    return resp.url != LOGIN_URL


def scrape_quotes(session: requests.Session) -> list[dict]:
    """Scrape quotes — some tags only visible when authenticated."""
    resp = session.get(QUOTES_URL, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")

    quotes = []
    for div in soup.select("div.quote"):
        quotes.append({
            "text": div.select_one("span.text").text.strip(),
            "author": div.select_one("small.author").text.strip(),
            "tags": [tag.text for tag in div.select("a.tag")],
        })
    return quotes


def main():
    with requests.Session() as session:
        logged_in = login(session)
        if logged_in:
            print("[green]Login successful![/green]")
        else:
            print("[yellow]Login may have failed — site accepted wrong credentials[/yellow]")

        quotes = scrape_quotes(session)
        print(f"\n[green]Scraped {len(quotes)} quotes[/green]")
        for q in quotes[:3]:
            print(q)


if __name__ == "__main__":
    main()
