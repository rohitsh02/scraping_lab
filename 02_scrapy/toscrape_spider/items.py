"""
Scrapy Item definitions — typed containers for scraped data.
"""

import scrapy


class BookItem(scrapy.Item):
    title = scrapy.Field()
    price = scrapy.Field()          # raw string: "£12.99"
    price_float = scrapy.Field()    # normalized float: 12.99
    rating = scrapy.Field()         # integer 1–5
    availability = scrapy.Field()
    category = scrapy.Field()
    url = scrapy.Field()
    image_url = scrapy.Field()


class QuoteItem(scrapy.Item):
    text = scrapy.Field()
    author = scrapy.Field()
    author_url = scrapy.Field()
    tags = scrapy.Field()           # list of tag strings
