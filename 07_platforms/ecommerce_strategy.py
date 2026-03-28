"""
Platform Strategy: E-Commerce Sites
Demo target: https://books.toscrape.com (legal sandbox mimicking e-commerce)
Real targets: Amazon, Flipkart, eBay, Shopify stores

STRATEGY DECISION TREE:
  1. Check if product data is in HTML (books.toscrape.com → YES → requests+BS4)
  2. Check for hidden XHR API (most modern e-commerce → intercept with Playwright)
  3. If Cloudflare-protected → use curl-cffi impersonation
  4. If IP-banned quickly → rotate residential proxies

REAL AMAZON NOTES:
  - Uses Cloudflare + PerimeterX + behavioral analysis
  - Requires: curl-cffi + rotating residential proxies + Playwright fallback
  - Price/availability often loaded async → network intercept preferred
  - Product reviews require authentication for full access
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
from rich import print
from rich.table import Table

BASE_URL = "https://books.toscrape.com"
HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"}
RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


def scrape_category_page(url: str, session: requests.Session) -> list[dict]:
    """Scrape a single category/listing page."""
    resp = session.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")

    products = []
    for article in soup.select("article.product_pod"):
        href = article.h3.a["href"].replace("../", "")
        products.append({
            "title": article.h3.a["title"],
            "price": article.select_one("p.price_color").text.strip(),
            "price_float": float(re.sub(r"[^\d.]", "", article.select_one("p.price_color").text.strip())),
            "rating": RATING_MAP.get(article.p["class"][1], 0),
            "in_stock": "In stock" in article.select_one("p.availability").text,
            "url": f"{BASE_URL}/catalogue/{href}",
        })
    return products


def scrape_product_detail(url: str, session: requests.Session) -> dict:
    """Scrape additional fields from a product detail page."""
    resp = session.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")

    # Product information table
    table = {}
    for row in soup.select("table.table tr"):
        key = row.th.text.strip()
        val = row.td.text.strip()
        table[key] = val

    return {
        "description": (soup.select_one("#product_description ~ p") or soup.new_tag("p")).text.strip(),
        "upc": table.get("UPC", ""),
        "num_reviews": int(table.get("Number of reviews", 0)),
    }


def scrape_all_books(max_pages: int = 3) -> list[dict]:
    """Scrape product listings across multiple pages."""
    all_products = []
    current_url = f"{BASE_URL}/catalogue/page-1.html"
    page = 1

    with requests.Session() as session:
        while current_url and page <= max_pages:
            print(f"[cyan]Page {page}: {current_url}[/cyan]")
            products = scrape_category_page(current_url, session)
            all_products.extend(products)

            # Pagination
            soup = BeautifulSoup(session.get(current_url, headers=HEADERS).text, "lxml")
            next_btn = soup.select_one("li.next a")
            current_url = f"{BASE_URL}/catalogue/{next_btn['href']}" if next_btn else None
            page += 1

    return all_products


def main():
    print("[bold]E-Commerce Scraping Strategy Demo[/bold]\n")
    products = scrape_all_books(max_pages=2)

    # Save to CSV via pandas
    df = pd.DataFrame(products)
    df.to_csv("ecommerce_output.csv", index=False)
    print(f"[green]Saved {len(df)} products to ecommerce_output.csv[/green]")

    # Summary stats
    table = Table(title="Price Distribution", show_lines=True)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Total products", str(len(df)))
    table.add_row("Avg price", f"£{df['price_float'].mean():.2f}")
    table.add_row("Min price", f"£{df['price_float'].min():.2f}")
    table.add_row("Max price", f"£{df['price_float'].max():.2f}")
    table.add_row("In stock", str(df['in_stock'].sum()))
    print(table)


if __name__ == "__main__":
    main()
