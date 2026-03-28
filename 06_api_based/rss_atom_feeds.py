"""
Strategy: RSS / Atom Feed Parsing
Library : feedparser
Best for: News sites, blogs, podcasts — the cleanest and most legal scraping method.
Platforms: BBC, Reuters, Hacker News, Python blogs, YouTube channels.

WHY RSS FIRST:
  RSS feeds are intentionally public, structured, and robots.txt-friendly.
  Always check for /feed, /rss, /atom.xml before scraping HTML.
"""

import feedparser
from rich import print
from rich.table import Table

FEEDS = {
    "Hacker News Top": "https://news.ycombinator.com/rss",
    "Python Blog":     "https://feeds.feedburner.com/PythonInsider",
    "Real Python":     "https://realpython.com/atom.xml",
}


def parse_feed(name: str, url: str) -> list[dict]:
    """Parse an RSS/Atom feed and return normalized entries."""
    # feedparser handles conditional GET automatically via ETag and Last-Modified
    feed = feedparser.parse(url)

    if feed.bozo:
        # bozo=True means the feed had parse errors but feedparser recovered
        print(f"[yellow]Warning: {name} feed has format issues (bozo=True)[/yellow]")

    entries = []
    for entry in feed.entries:
        entries.append({
            "title":     entry.get("title", ""),
            "link":      entry.get("link", ""),
            "published": entry.get("published", ""),
            "summary":   entry.get("summary", "")[:120] + "...",
            "tags":      [t.term for t in entry.get("tags", [])],
        })
    return entries


def conditional_get_demo():
    """
    Conditional GET: skip re-downloading if feed hasn't changed.
    feedparser stores etag/modified from the last response.
    Pass them back on the next request to get a 304 Not Modified.
    """
    url = FEEDS["Hacker News Top"]

    # First fetch — full download
    feed1 = feedparser.parse(url)
    etag = getattr(feed1, "etag", None)
    modified = getattr(feed1, "modified", None)

    print(f"\n[cyan]First fetch status  : {feed1.status}[/cyan]")
    print(f"ETag   : {etag}")
    print(f"Modified: {modified}")

    # Second fetch — conditional: server returns 304 if unchanged
    feed2 = feedparser.parse(url, etag=etag, modified=modified)
    print(f"Second fetch status : {feed2.status}  (304 = not modified, saved bandwidth)")


def main():
    for name, url in FEEDS.items():
        entries = parse_feed(name, url)
        table = Table(title=f"{name} — {len(entries)} entries", show_lines=True)
        table.add_column("Title", style="cyan", max_width=55)
        table.add_column("Published", style="green", width=20)

        for e in entries[:5]:
            table.add_row(e["title"], e["published"])
        print(table)

    conditional_get_demo()


if __name__ == "__main__":
    main()
