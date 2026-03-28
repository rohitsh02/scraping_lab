"""
Platform Strategy: Job Boards
Demo target: https://realpython.com/jobs/  (safe, public)
Real targets: Indeed, LinkedIn Jobs, Glassdoor, Naukri

CHALLENGES:
  - IP rate limiting (Indeed bans datacenter IPs quickly)
  - Login walls (LinkedIn Jobs requires authentication)
  - Pagination with dynamic URLs or cursor-based
  - Frequent layout changes requiring selector updates

STRATEGY:
  1. Check for API (LinkedIn has a Partner API, Indeed has Publisher API)
  2. Use RSS/sitemap if available
  3. requests + BS4 for static listings (works on many job boards)
  4. Playwright for JS-rendered boards
  5. Rotate residential proxies for Indeed/Glassdoor
"""

import time
import random

import requests
from bs4 import BeautifulSoup
import pandas as pd
from rich import print
from rich.table import Table

BASE_URL = "https://realpython.com"
JOBS_URL = "https://realpython.com/jobs/"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/124.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.google.com/",
}


def scrape_job_listings(url: str, session: requests.Session) -> list[dict]:
    """Scrape job cards from a listing page."""
    resp = session.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")

    jobs = []

    # Real Python jobs page structure
    for card in soup.select("div.card, article, li.job"):
        title_el = card.select_one("h2 a, h3 a, .job-title a")
        company_el = card.select_one(".company, .employer, [class*='company']")
        location_el = card.select_one(".location, [class*='location']")
        link = title_el["href"] if title_el and title_el.get("href") else ""

        if not title_el:
            continue

        jobs.append({
            "title": title_el.text.strip(),
            "company": company_el.text.strip() if company_el else "",
            "location": location_el.text.strip() if location_el else "",
            "url": link if link.startswith("http") else BASE_URL + link,
        })

    return jobs


def scrape_job_detail(url: str, session: requests.Session) -> dict:
    """Scrape full job description from a detail page."""
    try:
        resp = session.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "lxml")

        description = soup.select_one("div.job-description, section.description, article")
        posted = soup.select_one("time, [class*='posted'], [class*='date']")

        return {
            "description": description.text[:500].strip() if description else "",
            "posted_date": posted.get("datetime", posted.text).strip() if posted else "",
        }
    except Exception:
        return {}


def scrape_with_pagination(max_pages: int = 3) -> list[dict]:
    """Scrape multiple pages of job listings."""
    all_jobs = []

    with requests.Session() as session:
        for page in range(1, max_pages + 1):
            url = JOBS_URL if page == 1 else f"{JOBS_URL}?page={page}"
            print(f"[cyan]Scraping page {page}[/cyan]")

            jobs = scrape_job_listings(url, session)
            if not jobs:
                print(f"[yellow]No jobs found on page {page} — stopping[/yellow]")
                break

            all_jobs.extend(jobs)
            time.sleep(random.uniform(1, 2))

    return all_jobs


def main():
    print("[bold]Job Board Scraping Strategy Demo[/bold]\n")

    jobs = scrape_with_pagination(max_pages=2)
    print(f"[green]Scraped {len(jobs)} job listings[/green]\n")

    if jobs:
        table = Table(title="Job Listings", show_lines=True)
        table.add_column("Title", style="cyan", max_width=40)
        table.add_column("Company", style="green", max_width=20)
        table.add_column("Location", style="yellow", max_width=20)
        for j in jobs[:8]:
            table.add_row(j["title"], j["company"], j["location"])
        print(table)

        # Save to CSV
        df = pd.DataFrame(jobs)
        df.to_csv("job_listings.csv", index=False)
        print(f"\n[green]Saved to job_listings.csv[/green]")
    else:
        print("[yellow]No jobs scraped — site structure may have changed[/yellow]")

    # Print real-world strategy advice
    print("""
[bold]Real Job Board Strategy Notes:[/bold]
  Indeed   : Blocks datacenter IPs. Use residential proxies + curl-cffi.
  LinkedIn : Requires login. Use Playwright with a real account + careful rate limiting.
             Official Partner API available for recruiters.
  Glassdoor: Cloudflare-protected. Use undetected-chromedriver or curl-cffi.
  Naukri   : Static HTML for listings. requests + BS4 works well.
  Remote.co: Simple static HTML. requests + BS4 sufficient.
""")


if __name__ == "__main__":
    main()
