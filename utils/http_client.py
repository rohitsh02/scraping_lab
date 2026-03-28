"""
Shared HTTP client wrapping requests.Session and httpx.AsyncClient.
Features: header rotation, retry logic, proxy injection, robots.txt checking.
"""

import time
import random
import urllib.robotparser
from urllib.parse import urlparse

import requests
import httpx
from tenacity import retry, wait_random_exponential, stop_after_attempt, retry_if_exception_type
from loguru import logger

from config import get_random_headers, get_random_proxy, MIN_DELAY, MAX_DELAY


# ── robots.txt cache ──────────────────────────────────────────────────────────
_robots_cache: dict[str, urllib.robotparser.RobotFileParser] = {}


def _get_robots(base_url: str) -> urllib.robotparser.RobotFileParser:
    if base_url not in _robots_cache:
        rp = urllib.robotparser.RobotFileParser()
        rp.set_url(f"{base_url}/robots.txt")
        try:
            rp.read()
        except Exception:
            pass  # if robots.txt unreachable, allow all
        _robots_cache[base_url] = rp
    return _robots_cache[base_url]


def is_allowed(url: str, user_agent: str = "*") -> bool:
    """Check robots.txt before scraping a URL."""
    parsed = urlparse(url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    rp = _get_robots(base)
    return rp.can_fetch(user_agent, url)


# ── Sync client ───────────────────────────────────────────────────────────────
class ScrapingSession:
    """
    A requests.Session wrapper with:
    - Automatic header rotation per request
    - Configurable retry with exponential backoff
    - Proxy injection
    - Human-like delays between requests
    """

    def __init__(self, respect_robots: bool = True, use_proxy: bool = False):
        self.session = requests.Session()
        self.respect_robots = respect_robots
        self.use_proxy = use_proxy

    @retry(
        retry=retry_if_exception_type((requests.Timeout, requests.ConnectionError)),
        wait=wait_random_exponential(multiplier=1, min=2, max=30),
        stop=stop_after_attempt(4),
    )
    def get(self, url: str, **kwargs) -> requests.Response:
        if self.respect_robots and not is_allowed(url):
            raise PermissionError(f"robots.txt disallows: {url}")

        headers = get_random_headers()
        proxy = get_random_proxy() if self.use_proxy else None

        logger.debug(f"GET {url}")
        resp = self.session.get(
            url,
            headers=headers,
            proxies=proxy,
            timeout=kwargs.pop("timeout", 15),
            **kwargs,
        )
        resp.raise_for_status()
        time.sleep(random.uniform(MIN_DELAY, MAX_DELAY))
        return resp

    def close(self):
        self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


# ── Async client ──────────────────────────────────────────────────────────────
class AsyncScrapingClient:
    """
    An httpx.AsyncClient wrapper with header rotation and retry.
    Use as an async context manager.
    """

    def __init__(self, concurrency: int = 10, use_proxy: bool = False):
        proxy = get_random_proxy() if use_proxy else None
        self.client = httpx.AsyncClient(
            proxies=proxy,
            timeout=httpx.Timeout(15),
            follow_redirects=True,
            http2=True,
        )
        self._sem = __import__("asyncio").Semaphore(concurrency)

    async def get(self, url: str, **kwargs) -> httpx.Response:
        async with self._sem:
            headers = get_random_headers()
            logger.debug(f"ASYNC GET {url}")
            resp = await self.client.get(url, headers=headers, **kwargs)
            resp.raise_for_status()
            await __import__("asyncio").sleep(random.uniform(MIN_DELAY, MAX_DELAY))
            return resp

    async def close(self):
        await self.client.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        await self.close()
