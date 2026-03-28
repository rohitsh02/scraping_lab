"""
Chapter 10: LinkedIn Scraping — Strategy Overview
==================================================

LinkedIn is the hardest major platform to scrape because:
  - ALL content is behind a login wall (no public HTML)
  - Every page load is fingerprinted (device, behavior, timing)
  - Datacenter IPs (AWS, GCP, DigitalOcean) are blocked instantly
  - Rate limit: ~80 profile views / day before soft-ban
  - Legal risk: ToS Section 8.2 + active litigation history (hiQ Labs case)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  APPROACHES (safest → most capable)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  1. Official API  ──────────────────────────────────────
     marketing.linkedin.com/developer
     • Best for: job listings, company pages, ad analytics
     • Needs: approved developer app
     • Rate limit: documented per endpoint
     • Risk: None (authorized)

  2. GDPR Data Export  ──────────────────────────────────
     Settings → Data Privacy → Get a copy of your data
     • Best for: your OWN full data (connections, messages, posts)
     • Frequency: once every 30 days
     • Risk: None

  3. li_at Cookie + Playwright  ─────────────────────────
     ← THIS IS WHAT cookie_auth_scraper.py USES
     • Best for: company posts, profile activity feeds
     • How: copy session cookie from your browser → inject into Playwright
     • Rate limit: ~80 profiles/day, 30–90s between requests
     • Risk: account suspension if abused

  4. CDP (Chrome DevTools Protocol)  ────────────────────
     Connect Playwright to your already-open Chrome
     • Best for: reusing your real browser session with all cookies
     • How: launch Chrome with --remote-debugging-port=9222
     • Risk: same as above

  5. linkedin-api (unofficial)  ─────────────────────────
     github.com/tomquirk/linkedin-api
     • Wraps LinkedIn's internal mobile API
     • uv add linkedin-api
     • Risk: Medium — frequently broken, TOS violation

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  WHY li_at COOKIE WORKS (and username/password doesn't)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  Automating the login form triggers:
    - Email + SMS verification challenges
    - "Unusual activity" account flags
    - Device trust re-verification

  The li_at cookie is LinkedIn's session token.
  When you paste it into Playwright, LinkedIn sees a request
  that looks exactly like your browser — same session, same account.

  HOW TO GET YOUR li_at COOKIE:
    1. Log into LinkedIn in Chrome
    2. Press F12 → Application tab → Cookies → www.linkedin.com
    3. Find the cookie named "li_at"
    4. Copy its Value

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ANTI-DETECTION STACK USED IN THIS CHAPTER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  Library             Purpose
  ──────────────────  ──────────────────────────────────
  playwright-stealth  Patches 50+ browser fingerprint signals
  playwright          Headless Chrome automation
  aiohttp             Async media file downloads

  Behavior mirroring:
  • Random scroll amounts (600–1000px)
  • Random delays between actions (0.5–3.5s)
  • "See more" button expansion before reading text
  • "Show more results" button clicking at feed end
  • Stop after 6 stale scrolls (no new posts)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  FILES IN THIS CHAPTER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  strategy_overview.py      ← you are here
  cookie_auth_scraper.py    ← scrapes posts via li_at cookie
  sanitize_posts.py         ← cleans raw posts for knowledge base ingestion

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  QUICK START
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  # Step 1: Scrape posts
  uv run python 10_linkedin/cookie_auth_scraper.py \\
      --cookie "<paste your li_at cookie here>" \\
      --urls "https://www.linkedin.com/company/yourcompany/posts/?feedView=all"

  # Step 2: Sanitize for knowledge base
  uv run python 10_linkedin/sanitize_posts.py \\
      --input  scripts/output/linkedin_<timestamp>/posts.json \\
      --output scripts/output/linkedin_<timestamp>/

  # Verbose mode (shows each scroll + post count)
  uv run python 10_linkedin/cookie_auth_scraper.py --cookie "..." -v

  # Connect to your open Chrome instead of cookie
  # (launch Chrome first: open -a "Google Chrome" --args --remote-debugging-port=9222)
  uv run python 10_linkedin/cookie_auth_scraper.py --cdp
"""

from rich import print
from rich.table import Table
from rich.panel import Panel


def show_approach_comparison():
    table = Table(title="LinkedIn Scraping Approaches", show_lines=True)
    table.add_column("Approach", style="cyan", width=25)
    table.add_column("What You Get", style="green", max_width=30)
    table.add_column("Rate Limit", style="yellow", width=18)
    table.add_column("Legal Risk", style="red", width=10)
    table.add_column("Setup", width=8)

    rows = [
        ("Official API",           "Jobs, companies, ads",   "Per-endpoint",     "None",   "Medium"),
        ("GDPR Export",            "Your own full data",     "1/30 days",        "None",   "Easy"),
        ("li_at Cookie+Playwright","Posts, feeds, profiles", "~80 views/day",    "Medium", "Easy"),
        ("CDP (open Chrome)",      "Same as above",          "~80 views/day",    "Medium", "Easy"),
        ("linkedin-api (unoff.)",  "Profile, connections",   "~80 views/day",    "Medium", "Easy"),
        ("Raw requests (no login)","Almost nothing",         "Instant block",    "High",   "Fails"),
    ]
    for r in rows:
        table.add_row(*r)
    print(table)


def show_cookie_instructions():
    print(Panel("""[bold cyan]How to get your li_at cookie:[/bold cyan]

  1. Log into LinkedIn in Chrome
  2. Press [bold]F12[/bold] → [bold]Application[/bold] tab → [bold]Cookies[/bold] → www.linkedin.com
  3. Find the cookie named [bold yellow]li_at[/bold yellow]
  4. Copy its [bold]Value[/bold] (starts with "AQED...")

  Then run:
    [green]uv run python 10_linkedin/cookie_auth_scraper.py --cookie "AQED..."[/green]

[bold yellow]Important:[/bold yellow] Never commit or share your li_at cookie.
It gives full access to your LinkedIn account.
""", title="Getting Your Session Cookie"))


if __name__ == "__main__":
    show_approach_comparison()
    print()
    show_cookie_instructions()
