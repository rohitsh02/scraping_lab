"""
Strategy: Rate Limiting & Human-like Request Pacing
Libraries: tenacity, asyncio, time, random
Best for: Avoiding 429 Too Many Requests and behavioral detection.

Techniques:
  1. Random delays between requests
  2. Retry with exponential backoff on 429/503
  3. Token bucket algorithm for sustained rate control
  4. Respect Retry-After header
  5. Async semaphore limiting
"""

import asyncio
import random
import time
import threading

import requests
from tenacity import (
    retry,
    wait_random_exponential,
    stop_after_attempt,
    retry_if_exception_type,
    before_sleep_log,
)
import logging
from rich import print

logger = logging.getLogger(__name__)


# ── 1. Random delays ──────────────────────────────────────────────────────────
def polite_get(url: str, session: requests.Session, min_s: float = 1.0, max_s: float = 3.0):
    """Fetch URL then sleep a random amount before returning."""
    resp = session.get(url, timeout=15)
    resp.raise_for_status()
    delay = random.uniform(min_s, max_s)
    print(f"  [dim]Sleeping {delay:.1f}s[/dim]")
    time.sleep(delay)
    return resp


# ── 2. tenacity retry on 429/503 ──────────────────────────────────────────────
class TooManyRequests(Exception):
    pass


@retry(
    retry=retry_if_exception_type(TooManyRequests),
    wait=wait_random_exponential(multiplier=2, min=5, max=60),
    stop=stop_after_attempt(5),
)
def resilient_get(url: str, session: requests.Session) -> requests.Response:
    resp = session.get(url, timeout=15)
    if resp.status_code == 429:
        retry_after = int(resp.headers.get("Retry-After", 10))
        print(f"[yellow]429 received. Retry-After: {retry_after}s[/yellow]")
        time.sleep(retry_after)
        raise TooManyRequests(f"429 on {url}")
    if resp.status_code in (500, 502, 503, 504):
        raise TooManyRequests(f"{resp.status_code} on {url}")
    resp.raise_for_status()
    return resp


# ── 3. Token Bucket Algorithm ─────────────────────────────────────────────────
class TokenBucket:
    """
    Classic token bucket rate limiter.
    rate = max requests per second
    capacity = burst allowance (how many tokens can accumulate)

    Usage:
        bucket = TokenBucket(rate=2, capacity=5)
        bucket.consume()   # blocks until a token is available
    """

    def __init__(self, rate: float, capacity: float):
        self.rate = rate        # tokens added per second
        self.capacity = capacity
        self.tokens = capacity
        self.last_refill = time.monotonic()
        self._lock = threading.Lock()

    def _refill(self):
        now = time.monotonic()
        elapsed = now - self.last_refill
        self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
        self.last_refill = now

    def consume(self, tokens: int = 1):
        """Block until `tokens` are available, then consume them."""
        while True:
            with self._lock:
                self._refill()
                if self.tokens >= tokens:
                    self.tokens -= tokens
                    return
            time.sleep(0.05)


# ── 4. Async semaphore + sleep ────────────────────────────────────────────────
async def async_rate_limited_fetch(
    urls: list[str],
    concurrency: int = 3,
    delay: float = 0.5,
) -> list[str]:
    """Fetch URLs with bounded concurrency and per-request delay."""
    import httpx

    sem = asyncio.Semaphore(concurrency)
    results = []

    async with httpx.AsyncClient(timeout=10) as client:
        async def fetch(url: str):
            async with sem:
                await asyncio.sleep(random.uniform(delay * 0.5, delay * 1.5))
                resp = await client.get(url)
                return resp.text[:50]

        results = await asyncio.gather(*[fetch(u) for u in urls], return_exceptions=True)

    return results


def main():
    print("[bold]Rate Limiting Demos[/bold]\n")

    # ── Demo 1: Random delays ──────────────────────────────────────────────────
    print("[cyan]1. Random delays between requests[/cyan]")
    with requests.Session() as session:
        for i, url in enumerate([
            "https://httpbin.org/get",
            "https://httpbin.org/get",
            "https://httpbin.org/get",
        ], 1):
            resp = polite_get(url, session, min_s=0.5, max_s=1.5)
            print(f"  Request {i}: {resp.status_code}")

    # ── Demo 2: Token bucket ───────────────────────────────────────────────────
    print("\n[cyan]2. Token bucket (max 2 req/sec)[/cyan]")
    bucket = TokenBucket(rate=2.0, capacity=5)
    with requests.Session() as session:
        for i in range(4):
            t0 = time.perf_counter()
            bucket.consume()
            resp = session.get("https://httpbin.org/status/200", timeout=10)
            print(f"  Request {i+1}: waited {time.perf_counter()-t0:.2f}s, status={resp.status_code}")

    # ── Demo 3: Async concurrent with rate limit ───────────────────────────────
    print("\n[cyan]3. Async concurrent (3 concurrent, 0.5s delay)[/cyan]")
    urls = ["https://httpbin.org/get"] * 6
    results = asyncio.run(async_rate_limited_fetch(urls, concurrency=3, delay=0.5))
    print(f"  Got {len(results)} responses")


if __name__ == "__main__":
    main()
