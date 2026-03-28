"""
Reference: How Anti-Bot Systems Detect Scrapers
No scraping here — just documentation + detection checks you can run yourself.

Detection layers (from easiest to hardest to bypass):
  1. IP-based
  2. HTTP header analysis
  3. Browser fingerprinting
  4. Behavioral analysis
  5. CAPTCHA challenges
  6. Honeypot traps
"""

import requests
from rich import print
from rich.table import Table
from rich.panel import Panel

# ── 1. IP-Based Detection ─────────────────────────────────────────────────────
IP_DETECTION = {
    "Rate limiting per IP": "Too many requests from one IP → 429 or temp ban",
    "Datacenter IP blacklists": "AWS/GCP/Azure IPs are pre-blocked on many sites",
    "Proxy/VPN detection": "Known proxy IP ranges flagged by MaxMind, IPinfo",
    "Geolocation mismatch": "US site receiving requests from unexpected country",
    "Shared IP reputation": "If others on the same IP were flagged, you inherit it",
}

# ── 2. HTTP Header Analysis ───────────────────────────────────────────────────
HEADER_DETECTION = {
    "Missing Accept-Language": "Real browsers always send this; bots often skip it",
    "Wrong header order": "Python requests sends headers in dict order; Chrome has fixed order",
    "Missing Sec-Fetch-* headers": "Chrome sends Sec-Fetch-Site, Sec-Fetch-Mode, etc.",
    "Missing sec-ch-ua headers": "Chrome 90+ sends client hints; bots don't",
    "TLS JA3 fingerprint mismatch": "requests/httpx have different JA3 than Chrome",
    "HTTP/1.1 instead of HTTP/2": "Chrome uses HTTP/2; old libs default to HTTP/1.1",
}

# ── 3. Browser Fingerprinting ─────────────────────────────────────────────────
BROWSER_FINGERPRINTING = {
    "navigator.webdriver === true":    "Set by all automation frameworks by default",
    "'HeadlessChrome' in User-Agent":  "Old headless Chrome leaked this string",
    "navigator.plugins.length === 0":  "Headless Chrome has no plugins",
    "navigator.languages === []":      "Headless Chrome may return empty array",
    "window.chrome undefined":         "Headless Chrome lacks window.chrome object",
    "Canvas fingerprint unique":       "Each browser renders canvas slightly differently",
    "WebGL renderer: SwiftShader":     "SwiftShader is the headless GPU software renderer",
    "AudioContext fingerprint":        "Audio processing produces device-unique output",
    "Screen: 0x0 or odd dimensions":   "Headless has no real screen; weird dimensions detected",
    "Consistent font rendering":       "Real devices have OS-specific font rendering",
}

# ── 4. Behavioral Analysis ────────────────────────────────────────────────────
BEHAVIORAL_DETECTION = {
    "Mouse moves in straight lines":     "Bots move mouse directly to target; humans curve",
    "Instant click after page load":     "Humans take 300-800ms to start interacting",
    "Regular request intervals":         "Bots request at exact intervals; humans vary",
    "No mouse movement before click":    "Humans move mouse before clicking",
    "Scroll jumps to bottom instantly":  "Humans scroll incrementally",
    "No focus/blur events":              "Real browsers fire focus events on tab switch",
    "Unusual time-on-page":              "< 1s or > 1h both suspicious",
    "No referrer chain":                 "Real users come from search/social, not direct",
}

# ── 5. CAPTCHA Challenges ─────────────────────────────────────────────────────
CAPTCHA_TYPES = {
    "reCAPTCHA v2": "Checkbox + image challenge. Bypass: 2captcha API or manual solve.",
    "reCAPTCHA v3": "Invisible. Returns risk score 0.0-1.0. < 0.5 = suspected bot.",
    "hCaptcha": "Image challenge (Cloudflare default). Bypass: Anti-Captcha API.",
    "Cloudflare Turnstile": "Behavioral analysis + challenge. Often passable with Playwright.",
    "Custom image CAPTCHAs": "Need OCR (Tesseract) or human-in-the-loop services.",
}

# ── 6. Honeypot Traps ─────────────────────────────────────────────────────────
HONEYPOTS = {
    "display:none links": "Invisible links that only a bot following all hrefs would visit",
    "CSS visibility:hidden forms": "Hidden form fields that humans never fill",
    "Off-screen elements": "Links positioned at -9999px; bots click them",
    "Fake pagination links": "Extra page links pointing to detection endpoints",
}


def check_my_headers():
    """
    Send a request to httpbin and see what headers the server receives.
    Highlights potentially suspicious headers.
    """
    print(Panel("[bold]Checking your request headers against httpbin[/bold]"))

    resp = requests.get("https://httpbin.org/headers", timeout=10)
    headers = resp.json().get("headers", {})

    suspicious = {
        "User-Agent": lambda v: "python-requests" in v or "httpx" in v,
        "Accept-Language": lambda v: v is None,
        "Sec-Fetch-Site": lambda v: v is None,
    }

    table = Table(show_lines=True)
    table.add_column("Header", style="cyan")
    table.add_column("Value", style="white", max_width=60)
    table.add_column("Status", style="bold")

    for k, v in headers.items():
        check = suspicious.get(k, lambda x: False)
        val = v or "[dim]not sent[/dim]"
        status = "[red]SUSPICIOUS[/red]" if check(v) else "[green]OK[/green]"
        table.add_row(k, val, status)

    # Check for missing critical headers
    for k, check in suspicious.items():
        if k not in headers:
            table.add_row(k, "[dim]MISSING[/dim]", "[red]SUSPICIOUS[/red]")

    print(table)


def print_reference():
    """Print all detection methods as a reference table."""
    sections = [
        ("IP-Based Detection", IP_DETECTION),
        ("HTTP Header Analysis", HEADER_DETECTION),
        ("Browser Fingerprinting", BROWSER_FINGERPRINTING),
        ("Behavioral Analysis", BEHAVIORAL_DETECTION),
        ("CAPTCHA Types", CAPTCHA_TYPES),
        ("Honeypot Traps", HONEYPOTS),
    ]

    for title, data in sections:
        table = Table(title=title, show_lines=True)
        table.add_column("Technique", style="cyan", max_width=35)
        table.add_column("Details", style="white", max_width=60)
        for k, v in data.items():
            table.add_row(k, v)
        print(table)


if __name__ == "__main__":
    print_reference()
    print()
    check_my_headers()
