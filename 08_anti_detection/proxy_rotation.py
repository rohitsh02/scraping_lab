"""
Strategy: Proxy Rotation
Libraries: requests, httpx, asyncio
Best for: Bypassing IP-based rate limits and bans.

Proxy types (cheapest → most effective):
  1. Free proxies    — unreliable, slow, mostly blocked already
  2. Datacenter      — cheap ($1–5/GB), fast, but IP ranges are blacklisted
  3. Residential     — real ISP IPs, very hard to block, expensive ($10–30/GB)
  4. Mobile          — most trusted IPs, most expensive, for hardest targets
"""

import asyncio
import random
import time

import requests
import httpx
from rich import print
from rich.table import Table

# ── Proxy list (replace with real proxies for production) ────────────────────
PROXY_LIST = [
    # "http://user:pass@proxy1:8080",
    # "socks5://user:pass@proxy2:1080",
]

CHECK_URL = "https://httpbin.org/ip"


# ── Proxy validation ──────────────────────────────────────────────────────────
def validate_proxy(proxy_url: str, timeout: int = 8) -> dict:
    """Test if a proxy is working by checking what IP the server sees."""
    proxy_dict = {"http": proxy_url, "https": proxy_url}
    try:
        t0 = time.perf_counter()
        resp = requests.get(CHECK_URL, proxies=proxy_dict, timeout=timeout)
        resp.raise_for_status()
        elapsed = time.perf_counter() - t0
        return {"proxy": proxy_url, "ip": resp.json().get("origin"), "ms": int(elapsed * 1000), "ok": True}
    except Exception as e:
        return {"proxy": proxy_url, "ip": None, "ms": None, "ok": False, "error": str(e)[:50]}


def validate_all(proxies: list[str]) -> list[dict]:
    """Validate all proxies and return working ones."""
    results = [validate_proxy(p) for p in proxies]
    working = [r for r in results if r["ok"]]

    table = Table(title="Proxy Validation Results", show_lines=True)
    table.add_column("Proxy", style="cyan", max_width=40)
    table.add_column("IP Seen", style="green")
    table.add_column("ms", style="yellow")
    table.add_column("Status")
    for r in results:
        table.add_row(
            r["proxy"][:40],
            r.get("ip") or "-",
            str(r.get("ms") or "-"),
            "[green]OK[/green]" if r["ok"] else f"[red]FAIL: {r.get('error','')}[/red]",
        )
    print(table)
    return working


# ── Rotating proxy with requests ──────────────────────────────────────────────
class RotatingProxySession:
    """Rotate through validated proxies on each request."""

    def __init__(self, proxies: list[str]):
        self.proxies = proxies
        self.index = 0
        self.session = requests.Session()

    def _next_proxy(self) -> dict | None:
        if not self.proxies:
            return None
        proxy = self.proxies[self.index % len(self.proxies)]
        self.index += 1
        return {"http": proxy, "https": proxy}

    def get(self, url: str, **kwargs) -> requests.Response:
        proxy = self._next_proxy()
        if proxy:
            print(f"  [cyan]Using proxy: {list(proxy.values())[0]}[/cyan]")
        resp = self.session.get(url, proxies=proxy, timeout=15, **kwargs)
        resp.raise_for_status()
        return resp


# ── Async proxy rotation with httpx ───────────────────────────────────────────
async def async_fetch_with_proxy(url: str, proxy: str | None) -> dict:
    """Single async fetch with a specific proxy."""
    proxy_url = proxy  # httpx accepts proxy as a plain URL string
    async with httpx.AsyncClient(proxies=proxy_url, timeout=10) as client:
        resp = await client.get(url)
        return {"proxy": proxy, "status": resp.status_code, "ip": resp.json().get("origin")}


async def async_rotating_demo(urls: list[str], proxies: list[str]):
    """Fetch multiple URLs, cycling through proxies."""
    tasks = [
        async_fetch_with_proxy(url, proxies[i % len(proxies)] if proxies else None)
        for i, url in enumerate(urls)
    ]
    return await asyncio.gather(*tasks, return_exceptions=True)


def main():
    if not PROXY_LIST:
        print("[yellow]No proxies configured in PROXY_LIST.[/yellow]")
        print("[cyan]Demo: fetching without proxy to show the pattern[/cyan]")

        # Demo without proxy — shows the architecture
        session = RotatingProxySession([])
        resp = session.get(CHECK_URL)
        print(f"Your IP (no proxy): {resp.json().get('origin')}")
        return

    working_proxies = validate_all(PROXY_LIST)
    print(f"\n[green]{len(working_proxies)}/{len(PROXY_LIST)} proxies are working[/green]")

    if working_proxies:
        proxy_urls = [p["proxy"] for p in working_proxies]
        session = RotatingProxySession(proxy_urls)
        for i in range(3):
            resp = session.get(CHECK_URL)
            print(f"Request {i+1}: IP = {resp.json().get('origin')}")


if __name__ == "__main__":
    main()
