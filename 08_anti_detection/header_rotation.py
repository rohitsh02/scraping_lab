"""
Strategy: Header Rotation & Complete Header Sets
Library : fake-useragent, requests
Best for: Avoiding simple UA-based blocking.

KEY INSIGHT: Don't just rotate User-Agent.
  Each browser UA requires matching companion headers.
  Chrome 124 must come with sec-ch-ua, Sec-Fetch-*, etc.
  Mismatched headers are MORE suspicious than consistent ones.
"""

import random
from collections import OrderedDict

import requests
from fake_useragent import UserAgent
from rich import print
from rich.table import Table

ua = UserAgent()

# ── Complete header sets per browser ──────────────────────────────────────────
# Order matters — Chrome always sends headers in this exact order.

def chrome_headers() -> OrderedDict:
    version = random.choice(["120", "121", "122", "123", "124"])
    return OrderedDict([
        ("User-Agent", f"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{version}.0.0.0 Safari/537.36"),
        ("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8"),
        ("Accept-Language", random.choice(["en-US,en;q=0.9", "en-GB,en;q=0.8", "en-US,en;q=0.5"])),
        ("Accept-Encoding", "gzip, deflate, br"),
        ("sec-ch-ua", f'"Chromium";v="{version}", "Google Chrome";v="{version}", "Not-A.Brand";v="99"'),
        ("sec-ch-ua-mobile", "?0"),
        ("sec-ch-ua-platform", random.choice(['"macOS"', '"Windows"', '"Linux"'])),
        ("Upgrade-Insecure-Requests", "1"),
        ("Sec-Fetch-Site", "none"),
        ("Sec-Fetch-Mode", "navigate"),
        ("Sec-Fetch-User", "?1"),
        ("Sec-Fetch-Dest", "document"),
        ("Connection", "keep-alive"),
    ])


def firefox_headers() -> OrderedDict:
    version = random.choice(["120", "121", "122", "123", "124"])
    return OrderedDict([
        ("User-Agent", f"Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:{version}.0) Gecko/20100101 Firefox/{version}.0"),
        ("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8"),
        ("Accept-Language", "en-US,en;q=0.5"),
        ("Accept-Encoding", "gzip, deflate, br"),
        ("Connection", "keep-alive"),
        ("Upgrade-Insecure-Requests", "1"),
        ("Sec-Fetch-Dest", "document"),
        ("Sec-Fetch-Mode", "navigate"),
        ("Sec-Fetch-Site", "none"),
        ("Sec-Fetch-User", "?1"),
    ])


HEADER_FACTORIES = [chrome_headers, firefox_headers]


def get_headers_with_referer(referer: str | None = None) -> OrderedDict:
    """Get random browser headers, optionally with a referer (e.g. from Google search)."""
    headers = random.choice(HEADER_FACTORIES)()
    if referer:
        headers["Referer"] = referer
        headers["Sec-Fetch-Site"] = "cross-site"
    return headers


def test_headers():
    """Send a request and compare what httpbin sees vs what we sent."""
    sent = get_headers_with_referer("https://www.google.com/search?q=books")
    resp = requests.get("https://httpbin.org/headers", headers=sent, timeout=10)
    received = resp.json().get("headers", {})

    table = Table(title="Headers sent vs received by server", show_lines=True)
    table.add_column("Header", style="cyan")
    table.add_column("Sent", style="yellow", max_width=50)
    table.add_column("Received", style="green", max_width=50)

    all_keys = sorted(set(list(sent.keys()) + list(received.keys())))
    for k in all_keys:
        s = sent.get(k, "[dim]not sent[/dim]")
        r = received.get(k, "[dim]not received[/dim]")
        table.add_row(k, str(s)[:50], str(r)[:50])

    print(table)


if __name__ == "__main__":
    print("[bold]Sample Chrome headers:[/bold]")
    for k, v in chrome_headers().items():
        print(f"  [cyan]{k}[/cyan]: {v}")

    print("\n[bold]Testing against httpbin...[/bold]")
    test_headers()
