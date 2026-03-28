"""
Programmatic Scrapy runner — no need for the `scrapy crawl` CLI.
Useful for embedding Scrapy inside larger Python scripts or pipelines.

Usage: uv run python 02_scrapy/run_spider.py
"""

import sys
import os

# Add the spider package to the path so Scrapy can find it
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "toscrape_spider"))
os.environ.setdefault("SCRAPY_SETTINGS_MODULE", "toscrape_spider.settings")

from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

from toscrape_spider.spiders.quotes_spider import QuotesSpider
from toscrape_spider.spiders.books_spider import BooksSpider


def run(spider_class, **extra_settings):
    settings = get_project_settings()
    settings.update(extra_settings)

    process = CrawlerProcess(settings)
    process.crawl(spider_class)
    process.start()   # blocks until all spiders finish


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run a Scrapy spider programmatically")
    parser.add_argument("spider", choices=["quotes", "books"], default="quotes", nargs="?")
    args = parser.parse_args()

    spider_map = {"quotes": QuotesSpider, "books": BooksSpider}
    run(spider_map[args.spider])
