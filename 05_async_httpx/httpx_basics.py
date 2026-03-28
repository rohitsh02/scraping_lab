"""
Strategy: httpx — async-capable drop-in for requests with HTTP/2 support
Library : httpx
Best for: Sites where HTTP/2 improves performance, or when mixing sync/async code.
"""

import httpx
from rich import print

URL = "https://books.toscrape.com"


# ── 1. Sync client (familiar requests-style API) ──────────────────────────────
def sync_demo():
    print("[bold cyan]── Sync httpx ──[/bold cyan]")
    with httpx.Client(follow_redirects=True, timeout=15) as client:
        resp = client.get(URL, headers={"User-Agent": "Mozilla/5.0 Chrome/124.0"})
        resp.raise_for_status()

        print(f"Status  : {resp.status_code}")
        print(f"HTTP ver: HTTP/{resp.http_version}")
        print(f"Encoding: {resp.encoding}")
        print(f"Time    : {resp.elapsed.total_seconds():.3f}s")
        print(f"Cookies : {dict(resp.cookies)}")
        print(f"Body len: {len(resp.text)} chars")


# ── 2. Async client ───────────────────────────────────────────────────────────
async def async_demo():
    import asyncio

    print("\n[bold cyan]── Async httpx ──[/bold cyan]")

    # Timeout breakdown: connect=5s, read=10s, write=5s, pool=5s
    timeout = httpx.Timeout(connect=5.0, read=10.0, write=5.0, pool=5.0)

    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        resp = await client.get(URL)
        resp.raise_for_status()
        print(f"Async status: {resp.status_code}")
        print(f"HTTP version: HTTP/{resp.http_version}")


# ── 3. Streaming a large response ─────────────────────────────────────────────
def stream_demo():
    print("\n[bold cyan]── Streaming response ──[/bold cyan]")
    total_bytes = 0

    with httpx.stream("GET", URL, timeout=15) as resp:
        for chunk in resp.iter_bytes(chunk_size=4096):
            total_bytes += len(chunk)

    print(f"Streamed {total_bytes:,} bytes without loading all into memory")


if __name__ == "__main__":
    import asyncio

    sync_demo()
    asyncio.run(async_demo())
    stream_demo()
