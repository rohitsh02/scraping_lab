"""
Central configuration for the scraping lab.
All modules import from here to stay consistent.
"""

import random
from fake_useragent import UserAgent

# ── Delays ────────────────────────────────────────────────────────────────────
MIN_DELAY = 1.0   # seconds between requests (minimum)
MAX_DELAY = 3.0   # seconds between requests (maximum)

# ── Proxies ───────────────────────────────────────────────────────────────────
# Fill in your own proxies or leave empty to scrape without proxies.
PROXIES = [
    # "http://user:pass@proxy1:8080",
    # "socks5://user:pass@proxy2:1080",
]

# ── Playwright ────────────────────────────────────────────────────────────────
PLAYWRIGHT_HEADLESS = True
PLAYWRIGHT_VIEWPORT = {"width": 1366, "height": 768}
PLAYWRIGHT_LAUNCH_ARGS = [
    "--no-sandbox",
    "--disable-blink-features=AutomationControlled",
]

# ── Scrapy ────────────────────────────────────────────────────────────────────
SCRAPY_SETTINGS = {
    "AUTOTHROTTLE_ENABLED": True,
    "AUTOTHROTTLE_START_DELAY": 1,
    "AUTOTHROTTLE_MAX_DELAY": 10,
    "CONCURRENT_REQUESTS_PER_DOMAIN": 2,
    "ROBOTSTXT_OBEY": True,
    "LOG_LEVEL": "INFO",
}

# ── Realistic browser headers ─────────────────────────────────────────────────
_BASE_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
}

_ACCEPT_LANGUAGES = [
    "en-US,en;q=0.9",
    "en-GB,en;q=0.8",
    "en-US,en;q=0.5",
]

_REFERERS = [
    "https://www.google.com/",
    "https://www.bing.com/",
    "",  # direct (no referer)
]

_ua = UserAgent()


def get_random_headers() -> dict:
    """Return a complete, realistic browser header set with a random UA."""
    headers = _BASE_HEADERS.copy()
    headers["User-Agent"] = _ua.random
    headers["Accept-Language"] = random.choice(_ACCEPT_LANGUAGES)
    referer = random.choice(_REFERERS)
    if referer:
        headers["Referer"] = referer
    return headers


def get_random_proxy() -> dict | None:
    """Return a random proxy dict for requests, or None if no proxies configured."""
    if not PROXIES:
        return None
    proxy = random.choice(PROXIES)
    return {"http": proxy, "https": proxy}
