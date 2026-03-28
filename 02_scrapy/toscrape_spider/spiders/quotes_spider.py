"""
Scrapy Basic Spider — manual next-page following, meta dict, errback.
Target: https://quotes.toscrape.com

Run: cd 02_scrapy && scrapy crawl quotes
"""

import scrapy
from toscrape_spider.items import QuoteItem


class QuotesSpider(scrapy.Spider):
    name = "quotes"
    start_urls = ["https://quotes.toscrape.com/page/1/"]

    def parse(self, response):
        """Parse the listing page — yields QuoteItems and follows next page."""
        page_num = response.meta.get("page", 1)
        self.logger.info(f"Parsing page {page_num}: {response.url}")

        for div in response.css("div.quote"):
            item = QuoteItem()
            item["text"] = div.css("span.text::text").get("").strip()
            item["author"] = div.css("small.author::text").get("").strip()
            item["author_url"] = response.urljoin(
                div.css("span a::attr(href)").get("")
            )
            item["tags"] = div.css("a.tag::text").getall()
            yield item

        # Manual pagination: follow the "Next →" button if it exists
        next_href = response.css("li.next a::attr(href)").get()
        if next_href:
            yield response.follow(
                next_href,
                callback=self.parse,
                meta={"page": page_num + 1},
                errback=self.on_error,
            )

    def on_error(self, failure):
        """errback: called when a request fails (network error, timeout, etc.)"""
        self.logger.error(f"Request failed: {failure.request.url} — {failure.value}")
