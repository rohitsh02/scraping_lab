# Scraping Lab

A comprehensive Python web scraping reference project covering every major strategy, library, platform, and anti-detection technique — from simple `requests` calls to full browser automation with fingerprint evasion.

All demo targets use **legal sandboxes** (`books.toscrape.com`, `quotes.toscrape.com`) unless noted otherwise.

---

## Setup

**Requires:** Python 3.13+, [uv](https://docs.astral.sh/uv/)

```bash
# Install all dependencies
uv sync

# Install Playwright browsers (needed for chapters 04, 10)
uv run playwright install chromium
```

---

## Project Structure

```
scraping_lab/
├── config.py                   Shared headers, delays, proxy config
├── utils/
│   ├── http_client.py          Reusable sync/async HTTP clients with retry + header rotation
│   ├── parsers.py              Text helpers: price cleaning, date parsing, email/phone extract
│   └── storage.py              JSONL, SQLite, MongoDB helpers
│
├── 01_requests_bs4/            Chapter 1 — Static HTML scraping
├── 02_scrapy/                  Chapter 2 — Scrapy framework
├── 03_selenium/                Chapter 3 — Selenium browser automation
├── 04_playwright/              Chapter 4 — Playwright (modern browser)
├── 05_async_httpx/             Chapter 5 — Async HTTP (httpx, aiohttp, curl-cffi)
├── 06_api_based/               Chapter 6 — API-first scraping
├── 07_platforms/               Chapter 7 — Platform-specific strategies
├── 08_anti_detection/          Chapter 8 — Bot detection & bypass techniques
├── 09_data_storage/            Chapter 9 — Storing scraped data
└── 10_linkedin/                Chapter 10 — LinkedIn (cookie-based)
```

---

## Chapters

### Chapter 1 — `requests` + BeautifulSoup

Static HTML scraping. The starting point for any scraper.

| File | What it shows |
|---|---|
| `basic_get.py` | `requests.Session` + BS4, UTF-8 fix, `raise_for_status` |
| `pagination.py` | Follow "next" buttons across 50 pages with `tenacity` retry |
| `form_login.py` | CSRF token extraction → POST login → scrape authenticated content |
| `xpath_css.py` | `lxml` XPath vs CSS selectors side-by-side on the same data |

```bash
uv run python 01_requests_bs4/basic_get.py
uv run python 01_requests_bs4/pagination.py
uv run python 01_requests_bs4/form_login.py
uv run python 01_requests_bs4/xpath_css.py
```

---

### Chapter 2 — Scrapy

Framework-style crawling with automatic throttling, pipelines, and link extraction.

| File | What it shows |
|---|---|
| `spiders/books_spider.py` | `CrawlSpider` with `Rule` + `LinkExtractor`, `ItemLoader` |
| `spiders/quotes_spider.py` | Basic `Spider`, manual pagination, `errback` error handling |
| `pipelines.py` | Duplicate filter → text cleaner → JSONL writer pipeline |
| `middlewares.py` | Proxy rotation + 403/429 retry middleware |
| `settings.py` | Production settings: AutoThrottle, ROBOTSTXT, retry codes |
| `run_spider.py` | Run spiders programmatically without the CLI |

```bash
# Via CLI
cd 02_scrapy && uv run scrapy crawl quotes
cd 02_scrapy && uv run scrapy crawl books

# Programmatically
uv run python 02_scrapy/run_spider.py quotes
uv run python 02_scrapy/run_spider.py books
```

---

### Chapter 3 — Selenium

Browser automation for JavaScript-heavy pages and form interaction.

| File | What it shows |
|---|---|
| `driver_setup.py` | Reusable `DriverFactory` for Chrome/Firefox with stealth mode |
| `dynamic_content.py` | Infinite scroll — scroll until no new content loads |
| `form_interaction.py` | `WebDriverWait`, `ActionChains`, screenshot on failure |
| `undetected_chrome.py` | `undetected-chromedriver` to bypass Cloudflare/PerimeterX |

```bash
uv run python 03_selenium/driver_setup.py
uv run python 03_selenium/dynamic_content.py
uv run python 03_selenium/form_interaction.py
uv run python 03_selenium/undetected_chrome.py
```

---

### Chapter 4 — Playwright

Modern browser automation — faster, more reliable, and better anti-detection than Selenium.

| File | What it shows |
|---|---|
| `sync_basics.py` | Sync API, `locator()`, page events, HTML capture |
| `async_scraper.py` | Parallel scraping with `asyncio.gather`, resource blocking |
| `intercept_network.py` | Intercept XHR/fetch responses to grab JSON directly |
| `stealth_playwright.py` | Human-like typing/scrolling + full `add_init_script` stealth bundle |

```bash
uv run python 04_playwright/sync_basics.py
uv run python 04_playwright/async_scraper.py
uv run python 04_playwright/intercept_network.py
uv run python 04_playwright/stealth_playwright.py
```

---

### Chapter 5 — Async HTTP

High-performance scraping without a browser.

| File | What it shows |
|---|---|
| `httpx_basics.py` | HTTP/2, streaming, sync vs async `httpx` |
| `concurrent_scraper.py` | Sequential vs async speedup benchmark (10x+ faster) |
| `aiohttp_example.py` | `asyncio.gather` vs `as_completed`, `TCPConnector` limits |
| `curl_cffi_tls.py` | TLS fingerprint impersonation — pass Cloudflare without a browser |

```bash
uv run python 05_async_httpx/httpx_basics.py
uv run python 05_async_httpx/concurrent_scraper.py
uv run python 05_async_httpx/aiohttp_example.py
uv run python 05_async_httpx/curl_cffi_tls.py
```

---

### Chapter 6 — API-Based Scraping

Find and use hidden APIs instead of parsing HTML — faster and more stable.

| File | What it shows |
|---|---|
| `reverse_engineer_api.py` | Replicate XHR calls found in DevTools Network tab |
| `graphql_scraper.py` | POST GraphQL queries with cursor-based pagination |
| `rss_atom_feeds.py` | `feedparser` with conditional GET (ETag / Last-Modified) |
| `sitemap_crawler.py` | `robots.txt` → `sitemap.xml` → full URL discovery |

```bash
uv run python 06_api_based/reverse_engineer_api.py
uv run python 06_api_based/rss_atom_feeds.py
uv run python 06_api_based/sitemap_crawler.py

# GraphQL (optional — set GITHUB_TOKEN for higher rate limits)
export GITHUB_TOKEN=ghp_your_token
uv run python 06_api_based/graphql_scraper.py
```

---

### Chapter 7 — Platform Strategies

Which technique to use for each type of site.

| File | Platform | Strategy used |
|---|---|---|
| `ecommerce_strategy.py` | Amazon-like stores | `requests` + BS4, CSV output |
| `news_media_strategy.py` | News sites | RSS first, then HTML, then OpenGraph meta |
| `social_media_strategy.py` | Reddit, Twitter, Instagram | Official APIs (PRAW, tweepy, instaloader) |
| `javascript_heavy_strategy.py` | React/Vue/Angular SPAs | Embedded JSON → network intercept → Playwright |
| `job_boards_strategy.py` | Job listing sites | `requests` + BS4, notes for Indeed/LinkedIn/Glassdoor |

```bash
uv run python 07_platforms/ecommerce_strategy.py
uv run python 07_platforms/news_media_strategy.py
uv run python 07_platforms/social_media_strategy.py
uv run python 07_platforms/javascript_heavy_strategy.py
uv run python 07_platforms/job_boards_strategy.py
```

**Strategy decision table:**

| Platform type | Best approach |
|---|---|
| Static HTML | `requests` + BS4/lxml |
| Paginated listings | `httpx` async |
| SPA (React/Vue) | Playwright network intercept → grab XHR API |
| Social media | Official API |
| Cloudflare-protected | `curl-cffi` TLS impersonation |
| Infinite scroll | Playwright scroll simulation |
| High-volume crawl | Scrapy with AutoThrottle |

---

### Chapter 8 — Anti-Detection

How sites detect bots and how to bypass each technique.

| File | What it covers |
|---|---|
| `detection_methods.py` | Reference: IP bans, header analysis, browser fingerprinting, behavioural, CAPTCHAs, honeypots. Includes a live header checker against `httpbin.org` |
| `header_rotation.py` | Complete browser-matched header sets (Chrome + Firefox) with correct ordering |
| `proxy_rotation.py` | Proxy validation, `requests` rotation, async `httpx` rotation |
| `rate_limiting.py` | Random delays, `tenacity` retry on 429, token bucket algorithm |
| `captcha_handling.py` | Manual pause, 2captcha API integration, reCAPTCHA v3 scoring explained |
| `fingerprint_evasion.py` | Full JS stealth bundle: Canvas noise, WebGL spoofing, AudioContext, Battery API |

```bash
uv run python 08_anti_detection/detection_methods.py
uv run python 08_anti_detection/header_rotation.py
uv run python 08_anti_detection/proxy_rotation.py
uv run python 08_anti_detection/rate_limiting.py
uv run python 08_anti_detection/captcha_handling.py
uv run python 08_anti_detection/fingerprint_evasion.py
```

---

### Chapter 9 — Data Storage

Save and query scraped data in multiple formats.

| File | What it shows |
|---|---|
| `save_to_csv_json.py` | `pandas` CSV/JSON, `csv.DictWriter` incremental append, deduplication |
| `save_to_sqlite.py` | SQLAlchemy ORM, upsert pattern, bulk insert, aggregate queries |
| `save_to_mongodb.py` | `pymongo` upsert, bulk insert, indexes, aggregation pipeline |
| `pipeline.py` | Full end-to-end: async fetch → BS4 parse → Pydantic validate → dedupe → SQLite + JSONL |

```bash
uv run python 09_data_storage/save_to_csv_json.py
uv run python 09_data_storage/save_to_sqlite.py

# Requires MongoDB running locally
# brew services start mongodb-community
uv run python 09_data_storage/save_to_mongodb.py

# Full pipeline
uv run python 09_data_storage/pipeline.py
```

---

### Chapter 10 — LinkedIn

Scraping LinkedIn posts via session cookie authentication.

> **Note:** Scraping LinkedIn violates their Terms of Service. Use only for your own
> content or with explicit permission. Never exceed ~80 profile views per day.

| File | What it shows |
|---|---|
| `strategy_overview.py` | All 5 approaches compared — Official API, GDPR export, cookie auth, CDP, linkedin-api |
| `cookie_auth_scraper.py` | Full scraper: `li_at` cookie injection, infinite scroll, "See more" expansion, image/doc download |
| `sanitize_posts.py` | Clean raw posts for knowledge base ingestion — strip names, hashtags, branding, short posts, duplicates |

**How to get your `li_at` cookie:**
1. Log into LinkedIn in Chrome
2. Press `F12` → **Application** → **Cookies** → `www.linkedin.com`
3. Copy the value of the `li_at` cookie

```bash
# Read the strategy overview first
uv run python 10_linkedin/strategy_overview.py

# Scrape posts (replace with your own URLs)
uv run python 10_linkedin/cookie_auth_scraper.py \
    --cookie "<your li_at cookie>" \
    --urls "https://www.linkedin.com/company/yourcompany/posts/?feedView=all"

# Sanitize the output
uv run python 10_linkedin/sanitize_posts.py \
    --input  scripts/output/linkedin_<timestamp>/posts.json \
    --output scripts/output/linkedin_<timestamp>/ \
    --personal-names "John Smith" \
    --company-names  "Your Company Name" \
    --topic my_domain
```

---

## Libraries Used

| Library | Purpose | Chapter |
|---|---|---|
| `requests` | Sync HTTP requests | 01, 06, 07, 08, 09 |
| `beautifulsoup4` | HTML parsing | 01, 03, 05, 07, 09 |
| `lxml` | Fast HTML/XML parser + XPath | 01 |
| `scrapy` | Full crawling framework | 02 |
| `selenium` | Browser automation (older API) | 03 |
| `playwright` | Browser automation (modern API) | 04, 07, 08, 10 |
| `playwright-stealth` | Patches 50+ browser fingerprint signals | 10 |
| `undetected-chromedriver` | Bypass Cloudflare/PerimeterX | 03 |
| `httpx` | Async HTTP with HTTP/2 | 05, 09 |
| `aiohttp` | Async HTTP, fine-grained control | 05, 10 |
| `curl-cffi` | TLS fingerprint impersonation | 05 |
| `feedparser` | RSS/Atom feed parsing | 06, 07 |
| `fake-useragent` | Random realistic User-Agent strings | config |
| `tenacity` | Retry logic with backoff | 01, 05, 08 |
| `pydantic` | Data validation for scraped records | 09 |
| `sqlalchemy` | SQLite ORM | 09 |
| `pymongo` | MongoDB client | 09 |
| `pandas` | CSV/JSON output, data manipulation | 07, 09 |
| `loguru` | Structured logging | 09 |
| `rich` | Pretty terminal output + progress bars | all |

---

## Ethical Guidelines

- **Check `robots.txt`** before scraping any site
- **Respect rate limits** — use delays between requests
- **Use official APIs** when available (Reddit, Twitter, YouTube)
- **Never scrape personal data** without legal basis (GDPR/CCPA)
- **Do not use** for spam, harassment, or competitive intelligence on individuals
- All demo targets (`books.toscrape.com`, `quotes.toscrape.com`, `httpbin.org`) are legal sandboxes designed for scraping practice
