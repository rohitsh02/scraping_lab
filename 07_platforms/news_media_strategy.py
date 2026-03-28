"""
Platform Strategy: News & Media Sites
Demo target: https://news.ycombinator.com (Hacker News — fully public)
Real targets: BBC, Reuters, TechCrunch, any news site

STRATEGY DECISION TREE:
  1. Check for RSS feed first → cleanest, fastest, most ethical
  2. Static HTML (HN, simple blogs) → requests + BS4
  3. JS-rendered (NYT, Guardian) → Playwright networkidle
  4. Paywall → skip (archive.ph is for reading, not for mass scraping)

OpenGraph / meta tags are your friend on news sites:
  <meta property="og:title">
  <meta name="author">
  <meta name="article:published_time">
  These are always in the HTML, even on JS-rendered sites.
"""

import requests
from bs4 import BeautifulSoup
import feedparser
from rich import print
from rich.table import Table

HN_URL = "https://news.ycombinator.com"
HN_RSS = "https://news.ycombinator.com/rss"
HEADERS = {"User-Agent": "Mozilla/5.0 Chrome/124.0"}


# ── Method 1: RSS (preferred for news) ───────────────────────────────────────
def scrape_via_rss() -> list[dict]:
    """Cleanest approach — structured data, no HTML parsing needed."""
    feed = feedparser.parse(HN_RSS)
    return [
        {
            "title": e.get("title", ""),
            "link": e.get("link", ""),
            "published": e.get("published", ""),
            "comments": e.get("comments", ""),
        }
        for e in feed.entries
    ]


# ── Method 2: HTML scraping ───────────────────────────────────────────────────
def scrape_via_html() -> list[dict]:
    """Direct HTML scraping of the Hacker News homepage."""
    resp = requests.get(HN_URL, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")

    stories = []
    for row in soup.select("tr.athing"):
        title_el = row.select_one("span.titleline > a")
        if not title_el:
            continue

        # The score/comments row is the next sibling
        subtext = row.find_next_sibling("tr")
        score_el = subtext.select_one("span.score") if subtext else None
        comments_el = subtext.select("a")[-1] if subtext else None

        stories.append({
            "id": row.get("id"),
            "title": title_el.text.strip(),
            "url": title_el.get("href", ""),
            "score": score_el.text if score_el else "0 points",
            "comments": comments_el.text if comments_el else "",
        })

    return stories


# ── Method 3: Extract OpenGraph metadata ──────────────────────────────────────
def extract_og_meta(article_url: str) -> dict:
    """
    Extract structured metadata from any article's OpenGraph tags.
    Works even when the article body is behind a paywall.
    """
    try:
        resp = requests.get(article_url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(resp.text, "lxml")
    except Exception as e:
        return {"error": str(e)}

    meta = {}
    og_tags = {
        "og:title": "title",
        "og:description": "description",
        "og:image": "image",
        "og:site_name": "site",
        "article:published_time": "published",
        "article:author": "author",
    }
    for prop, key in og_tags.items():
        tag = soup.find("meta", property=prop) or soup.find("meta", attrs={"name": prop})
        if tag:
            meta[key] = tag.get("content", "")

    return meta


def main():
    print("[bold]News Scraping Strategy Comparison[/bold]\n")

    # RSS
    print("[cyan]Method 1: RSS Feed[/cyan]")
    rss_stories = scrape_via_rss()
    print(f"RSS returned {len(rss_stories)} stories")

    # HTML
    print("\n[cyan]Method 2: HTML Scraping[/cyan]")
    html_stories = scrape_via_html()

    table = Table(title="Top HN Stories (HTML)", show_lines=True)
    table.add_column("Title", style="cyan", max_width=55)
    table.add_column("Score", style="green", width=12)
    table.add_column("Comments", width=12)
    for s in html_stories[:5]:
        table.add_row(s["title"], s["score"], s["comments"])
    print(table)

    # OpenGraph from first story
    if html_stories and html_stories[0]["url"].startswith("http"):
        print("\n[cyan]Method 3: OpenGraph metadata from first story[/cyan]")
        og = extract_og_meta(html_stories[0]["url"])
        for k, v in og.items():
            print(f"  {k}: {v[:80]}")


if __name__ == "__main__":
    main()
