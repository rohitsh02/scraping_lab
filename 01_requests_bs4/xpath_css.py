"""
Strategy: lxml XPath vs CSS Selectors (Side-by-Side)
Target : https://books.toscrape.com
Shows  : Two ways to extract the same data — choose based on complexity.

XPath  → better for complex traversals, sibling/ancestor navigation
CSS    → cleaner syntax for class/attribute selectors, easier to read
"""

import requests
from lxml import html
from rich import print
from rich.table import Table

URL = "https://books.toscrape.com"
HEADERS = {"User-Agent": "Mozilla/5.0 Chrome/124.0"}


def fetch_lxml_tree(url: str) -> html.HtmlElement:
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    return html.fromstring(resp.content)


# ── XPath extraction ──────────────────────────────────────────────────────────
def extract_with_xpath(tree: html.HtmlElement) -> list[dict]:
    """Use XPath expressions to navigate the DOM tree."""
    books = []
    for article in tree.xpath("//article[@class='product_pod']"):
        # @title attribute of <a> inside <h3>
        title = article.xpath(".//h3/a/@title")[0]

        # text content of first <p> with class containing "price_color"
        price = article.xpath(".//p[contains(@class,'price_color')]/text()")[0].strip()

        # second class on <p class="star-rating Five"> gives the word rating
        rating_word = article.xpath(".//p[contains(@class,'star-rating')]/@class")[0].split()[1]

        books.append({"title": title, "price": price, "rating": rating_word})
    return books


# ── CSS Selector extraction ───────────────────────────────────────────────────
def extract_with_css(tree: html.HtmlElement) -> list[dict]:
    """Use CSS selectors via lxml.cssselect (same data, cleaner syntax)."""
    from lxml.cssselect import CSSSelector

    article_sel = CSSSelector("article.product_pod")
    title_sel = CSSSelector("h3 > a")
    price_sel = CSSSelector("p.price_color")
    rating_sel = CSSSelector("p.star-rating")

    books = []
    for article in article_sel(tree):
        title = title_sel(article)[0].get("title")
        price = price_sel(article)[0].text_content().strip()
        rating_classes = rating_sel(article)[0].get("class", "").split()
        rating_word = rating_classes[1] if len(rating_classes) > 1 else "?"

        books.append({"title": title, "price": price, "rating": rating_word})
    return books


def main():
    tree = fetch_lxml_tree(URL)

    xpath_books = extract_with_xpath(tree)
    css_books = extract_with_css(tree)

    # Verify both methods return identical data
    assert xpath_books == css_books, "XPath and CSS results differ!"

    table = Table(title="Books (first 5) — XPath == CSS ✓", show_lines=True)
    table.add_column("Title", style="cyan", max_width=40)
    table.add_column("Price", style="green")
    table.add_column("Rating", style="yellow")

    for book in xpath_books[:5]:
        table.add_row(book["title"], book["price"], book["rating"])

    print(table)
    print(f"\n[green]Both strategies returned {len(xpath_books)} books.[/green]")


if __name__ == "__main__":
    main()
