"""
Custom Scrapy Downloader Middleware.
Demonstrates: proxy rotation, 403/429 retry, connection error handling.
"""

import random
import time
import logging

from scrapy.http import Request, Response
from scrapy.exceptions import NotConfigured

logger = logging.getLogger(__name__)

# ── Proxy rotation ────────────────────────────────────────────────────────────
PROXY_LIST = [
    # "http://user:pass@proxy1:8080",
    # "socks5://user:pass@proxy2:1080",
]


class RotatingProxyMiddleware:
    """Inject a random proxy from PROXY_LIST on every request."""

    def __init__(self):
        if not PROXY_LIST:
            raise NotConfigured("PROXY_LIST is empty — RotatingProxyMiddleware disabled")

    def process_request(self, request: Request, spider):
        proxy = random.choice(PROXY_LIST)
        request.meta["proxy"] = proxy
        logger.debug(f"Using proxy: {proxy}")


# ── Block / rate-limit retry ──────────────────────────────────────────────────
class RetryOnBlockMiddleware:
    """
    Retry requests that receive 403 or 429 responses.
    429 respects the Retry-After header; 403 uses exponential backoff.
    """

    MAX_RETRY = 3

    def process_response(self, request: Request, response: Response, spider):
        retry_count = request.meta.get("retry_count", 0)

        if response.status == 429:
            retry_after = int(response.headers.get("Retry-After", 60))
            if retry_count < self.MAX_RETRY:
                logger.warning(f"429 received — waiting {retry_after}s before retry")
                time.sleep(retry_after)
                return self._retry(request, retry_count, spider)

        if response.status == 403:
            if retry_count < self.MAX_RETRY:
                wait = 2 ** retry_count * random.uniform(1, 2)
                logger.warning(f"403 received — waiting {wait:.1f}s before retry")
                time.sleep(wait)
                return self._retry(request, retry_count, spider)

        return response

    def process_exception(self, request: Request, exception, spider):
        retry_count = request.meta.get("retry_count", 0)
        if retry_count < self.MAX_RETRY:
            logger.warning(f"Connection error: {exception} — retrying")
            return self._retry(request, retry_count, spider)

    @staticmethod
    def _retry(request: Request, retry_count: int, spider) -> Request:
        new_request = request.copy()
        new_request.meta["retry_count"] = retry_count + 1
        new_request.dont_filter = True
        return new_request
