"""
Scrapy CrawlSpider — automatic link following via Rule + LinkExtractor.
Crawls all category pages and book detail pages on books.toscrape.com.

Run: cd 02_scrapy && scrapy crawl books -s ROBOTSTXT_OBEY=False
     (books.toscrape.com has no robots.txt restrictions)
"""

import re

import scrapy
from scrapy.spiders import CrawlSpider, Rule
from scrapy.linkextractors import LinkExtractor
from itemloaders import ItemLoader
from itemloaders.processors import TakeFirst, MapCompose, Join

from toscrape_spider.items import BookItem

RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


def parse_price(value: str) -> float | None:
    """Strip currency symbol and convert to float."""
    match = re.search(r"[\d.]+", value)
    return float(match.group()) if match else None


def map_rating(value: str) -> int:
    """Convert word rating from class name to integer."""
    for word, num in RATING_MAP.items():
        if word in value:
            return num
    return 0


class BooksSpider(CrawlSpider):
    name = "books"
    allowed_domains = ["books.toscrape.com"]
    start_urls = ["https://books.toscrape.com/"]

    rules = (
        # Follow category links in the sidebar
        Rule(LinkExtractor(restrict_css="ul.nav-list a"), follow=True),
        # Follow pagination "next" buttons
        Rule(LinkExtractor(restrict_css="li.next a"), follow=True),
        # Follow individual book detail links — call parse_book
        Rule(LinkExtractor(restrict_css="article.product_pod h3 a"), callback="parse_book"),
    )

    def parse_book(self, response):
        """Extract all fields from a book detail page using ItemLoader."""
        loader = ItemLoader(item=BookItem(), response=response)

        # TakeFirst() picks the first (and usually only) value from the list
        loader.default_output_processor = TakeFirst()

        loader.add_css("title",        "h1::text")
        loader.add_css("price",        "p.price_color::text",
                       MapCompose(str.strip))
        loader.add_css("price_float",  "p.price_color::text",
                       MapCompose(str.strip, parse_price))
        loader.add_css("availability", "p.availability::text",
                       MapCompose(str.strip))

        # Rating is encoded as a CSS class name: "star-rating Three"
        rating_class = response.css("p.star-rating::attr(class)").get("")
        loader.add_value("rating", rating_class, MapCompose(map_rating))

        # Category from breadcrumb (3rd <li>)
        loader.add_css("category", "ul.breadcrumb li:nth-child(3) a::text")
        loader.add_value("url", response.url)
        loader.add_css("image_url", "div.item.active img::attr(src)",
                       MapCompose(lambda x: "https://books.toscrape.com/" + x.lstrip("../")))

        yield loader.load_item()
