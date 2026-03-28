"""
Production-grade Scrapy settings for books.toscrape.com
"""

BOT_NAME = "toscrape_spider"
SPIDER_MODULES = ["toscrape_spider.spiders"]
NEWSPIDER_MODULE = "toscrape_spider.spiders"

# ── Politeness ────────────────────────────────────────────────────────────────
ROBOTSTXT_OBEY = True
DOWNLOAD_DELAY = 1                    # base delay between requests (seconds)
RANDOMIZE_DOWNLOAD_DELAY = True       # adds 0.5x–1.5x random jitter

AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 1
AUTOTHROTTLE_MAX_DELAY = 10
AUTOTHROTTLE_TARGET_CONCURRENCY = 2.0  # aim for ~2 concurrent requests
AUTOTHROTTLE_DEBUG = False

CONCURRENT_REQUESTS = 8
CONCURRENT_REQUESTS_PER_DOMAIN = 2
CONCURRENT_REQUESTS_PER_IP = 0

# ── Headers ───────────────────────────────────────────────────────────────────
DEFAULT_REQUEST_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
}

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

# ── Middlewares ───────────────────────────────────────────────────────────────
DOWNLOADER_MIDDLEWARES = {
    # Random user-agent per request (scrapy-user-agents)
    "scrapy.downloadermiddlewares.useragent.UserAgentMiddleware": None,
    "scrapy_user_agents.middlewares.RandomUserAgentMiddleware": 400,
    # Custom middleware for retry on 403/429
    "toscrape_spider.middlewares.RetryOnBlockMiddleware": 550,
}

# ── Pipelines ─────────────────────────────────────────────────────────────────
ITEM_PIPELINES = {
    "toscrape_spider.pipelines.DuplicateFilterPipeline": 100,
    "toscrape_spider.pipelines.CleanTextPipeline": 200,
    "toscrape_spider.pipelines.JsonWriterPipeline": 800,
}

# ── Retry ─────────────────────────────────────────────────────────────────────
RETRY_ENABLED = True
RETRY_TIMES = 3
RETRY_HTTP_CODES = [429, 500, 502, 503, 504]

# ── Output ────────────────────────────────────────────────────────────────────
LOG_LEVEL = "INFO"
FEEDS = {}   # using custom pipeline instead of built-in feed exporters

# ── Cache (useful during development) ────────────────────────────────────────
HTTPCACHE_ENABLED = False   # set True to cache responses during dev
HTTPCACHE_EXPIRATION_SECS = 3600
HTTPCACHE_DIR = ".scrapy_cache"
