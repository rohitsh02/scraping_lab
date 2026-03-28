"""
Strategy: TLS Fingerprint Impersonation with curl-cffi
Library : curl-cffi
Best for: Sites protected by Cloudflare, Akamai, or any TLS fingerprint checks.

WHY THIS MATTERS:
  Standard Python HTTP libraries (requests, httpx) have a recognizable TLS
  "fingerprint" (JA3 hash). Cloudflare and Akamai compare this fingerprint
  to what a real browser would send. Mismatch = 403.

  curl-cffi uses libcurl compiled with BoringSSL and can exactly mimic Chrome,
  Firefox, Safari, or Edge TLS handshakes — the fingerprint matches 1:1.

Supported impersonation targets (pass as impersonate=):
  chrome99, chrome100, chrome101, ..., chrome124
  firefox99, firefox100, ..., firefox120
  safari15_3, safari15_5, safari17_0
  edge99, edge101
"""

from curl_cffi import requests as cf_requests
from rich import print

TEST_URL = "https://httpbin.org/headers"  # safe target to inspect request headers


def demo_sync():
    """Synchronous curl-cffi request impersonating Chrome 124."""
    print("[bold cyan]── curl-cffi sync (Chrome impersonation) ──[/bold cyan]")

    resp = cf_requests.get(TEST_URL, impersonate="chrome124", timeout=15)
    resp.raise_for_status()

    print(f"Status : {resp.status_code}")
    headers_sent = resp.json().get("headers", {})

    # Show headers that prove we look like Chrome
    important = ["User-Agent", "Sec-Ch-Ua", "Sec-Fetch-Site", "Accept-Language"]
    for key in important:
        val = headers_sent.get(key, "[not sent]")
        print(f"  {key}: [green]{val}[/green]")


async def demo_async():
    """Async curl-cffi using AsyncSession."""
    from curl_cffi.requests import AsyncSession

    print("\n[bold cyan]── curl-cffi async ──[/bold cyan]")

    async with AsyncSession(impersonate="chrome124") as session:
        resp = await session.get(TEST_URL)
        print(f"Async status: {resp.status_code}")
        print(f"UA seen     : {resp.json()['headers'].get('User-Agent', '?')}")


def demo_session_reuse():
    """
    Session reuse persists cookies and connection pool — important for
    sites that track session state to detect bots.
    """
    print("\n[bold cyan]── Session reuse (cookie persistence) ──[/bold cyan]")

    with cf_requests.Session(impersonate="chrome124") as session:
        r1 = session.get("https://httpbin.org/cookies/set/visited/true")
        r2 = session.get("https://httpbin.org/cookies")
        print(f"Cookies after two requests: {r2.json()}")


if __name__ == "__main__":
    import asyncio

    demo_sync()
    asyncio.run(demo_async())
    demo_session_reuse()
