"""
Strategy: Sitemap-based URL Discovery
Library : requests, xml.etree.ElementTree (stdlib)
Best for: Discovering ALL pages of a site before scraping — systematic and polite.

WORKFLOW:
  1. Check robots.txt for Sitemap: directive
  2. Parse sitemap.xml — may be a sitemapindex (contains more sitemaps)
  3. Flatten all URLs, optionally filter by changefreq / priority / lastmod
"""

import xml.etree.ElementTree as ET
import urllib.robotparser
from urllib.parse import urljoin, urlparse

import requests
from rich import print
from rich.table import Table

TARGET = "https://books.toscrape.com"
HEADERS = {"User-Agent": "Mozilla/5.0 Chrome/124.0"}

# XML namespaces used in sitemaps
NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


def find_sitemap_from_robots(base_url: str) -> list[str]:
    """Read robots.txt and extract all Sitemap: directives."""
    rp = urllib.robotparser.RobotFileParser()
    rp.set_url(f"{base_url}/robots.txt")
    try:
        rp.read()
        sitemaps = rp.site_maps()
        return list(sitemaps) if sitemaps else []
    except Exception:
        return []


def fetch_xml(url: str) -> ET.Element | None:
    """Fetch an XML document and return its root element."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        return ET.fromstring(resp.content)
    except Exception as e:
        print(f"[red]Failed to fetch {url}: {e}[/red]")
        return None


def parse_sitemap(url: str) -> list[dict]:
    """
    Recursively parse a sitemap URL.
    Handles both <sitemapindex> (index of sitemaps) and <urlset> (list of URLs).
    """
    root = fetch_xml(url)
    if root is None:
        return []

    urls = []

    # Is this a sitemap index? (contains <sitemap> children)
    if root.tag.endswith("sitemapindex"):
        for sitemap_tag in root.findall("sm:sitemap", NS):
            child_loc = sitemap_tag.findtext("sm:loc", namespaces=NS)
            if child_loc:
                print(f"  [yellow]→ child sitemap: {child_loc}[/yellow]")
                urls.extend(parse_sitemap(child_loc))

    # Or a URL set? (contains <url> children)
    elif root.tag.endswith("urlset"):
        for url_tag in root.findall("sm:url", NS):
            loc = url_tag.findtext("sm:loc", namespaces=NS)
            lastmod = url_tag.findtext("sm:lastmod", namespaces=NS)
            changefreq = url_tag.findtext("sm:changefreq", namespaces=NS)
            priority = url_tag.findtext("sm:priority", namespaces=NS)

            if loc:
                urls.append({
                    "url": loc,
                    "lastmod": lastmod,
                    "changefreq": changefreq,
                    "priority": float(priority) if priority else None,
                })

    return urls


def discover_all_urls(base_url: str) -> list[dict]:
    """Full discovery: robots.txt → sitemap → all URLs."""
    sitemap_urls = find_sitemap_from_robots(base_url)

    if not sitemap_urls:
        # Fallback: try common sitemap locations
        for path in ["/sitemap.xml", "/sitemap_index.xml", "/sitemap/"]:
            sitemap_urls.append(urljoin(base_url, path))

    print(f"[cyan]Sitemap URLs found: {sitemap_urls}[/cyan]")

    all_urls = []
    for sm_url in sitemap_urls:
        all_urls.extend(parse_sitemap(sm_url))

    return all_urls


def main():
    print(f"[bold]Discovering URLs for {TARGET}[/bold]\n")
    urls = discover_all_urls(TARGET)

    if not urls:
        print("[yellow]No sitemap found — fall back to crawling from homepage.[/yellow]")
        return

    table = Table(title=f"Found {len(urls)} URLs", show_lines=True)
    table.add_column("URL", max_width=60, style="cyan")
    table.add_column("Priority", style="green", width=10)
    table.add_column("Last Mod", style="yellow", width=12)

    for u in urls[:10]:
        table.add_row(u["url"], str(u["priority"] or ""), u["lastmod"] or "")
    print(table)

    # Filter: only high-priority URLs worth scraping
    high_priority = [u for u in urls if (u["priority"] or 0) >= 0.8]
    print(f"\n[green]High-priority URLs (≥0.8): {len(high_priority)}[/green]")


if __name__ == "__main__":
    main()
