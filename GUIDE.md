# Scraping Lab — Chapter Guide

You already know Chapter 9 (data storage) and Chapter 10 (LinkedIn).
This guide explains every other chapter — what it does, when to use it, and how it connects to real scraping work.

---

## Chapter 1 — `requests` + BeautifulSoup

**The simplest way to scrape.** Your script sends an HTTP request (like a browser would), gets the HTML back, and picks out the data you want.

**When to use:** Any website where the content is already in the HTML when the page loads. No JavaScript needed.

**Real examples:** Wikipedia, news articles, government data sites, product listings on simple stores.

```bash
# Scrapes book titles, prices, ratings from books.toscrape.com
uv run python 01_requests_bs4/basic_get.py

# Same site but goes through all 50 pages automatically
uv run python 01_requests_bs4/pagination.py

# Logs into a site first, then scrapes protected content
uv run python 01_requests_bs4/form_login.py
```

**How it connects to your work:** If you ever need to scrape a simple website that doesn't need login or JavaScript — start here. It's the fastest and lightest approach.

---

## Chapter 2 — Scrapy

**A full scraping framework** — instead of writing one script, you write a "spider" and Scrapy handles all the boring parts automatically: following links, managing delays, retrying failed requests, saving output.

**When to use:** When you need to scrape an **entire website** (hundreds or thousands of pages), not just one page.

**Real examples:** Scraping all products from an e-commerce site, crawling all articles from a news site, building a search index.

```bash
# Crawls ALL books across all categories automatically
uv run python 02_scrapy/run_spider.py books

# Crawls all quotes across all pages
uv run python 02_scrapy/run_spider.py quotes
```

**How it connects to your work:** If you needed to scrape not just one LinkedIn company's posts but 50 companies — you'd build a Scrapy spider for it. One command, it handles everything.

---

## Chapter 3 — Selenium

**Controls a real Chrome browser** from Python. The browser opens, clicks buttons, fills forms, scrolls — exactly like a human would.

**When to use:** When the page loads content via JavaScript **after** the initial HTML. `requests` would get an empty page; Selenium gets the full rendered content.

**Real examples:** Infinite scroll feeds, pages that load data on click, sites that require human-like interaction.

```bash
# Opens Chrome, scrolls an infinite-scroll page, collects all posts
uv run python 03_selenium/dynamic_content.py

# Opens Chrome, fills a login form, submits it
uv run python 03_selenium/form_interaction.py
```

**How it connects to your work:** LinkedIn's feed is JavaScript-rendered. Your `linkdin_profile_scraper.py` uses Playwright (chapter 4) which is the modern version of Selenium — same idea, better API.

---

## Chapter 4 — Playwright

**Same as Selenium but newer, faster, and harder to detect.** Also supports async so you can scrape multiple pages at the same time.

**When to use:** Any JavaScript-heavy site. Prefer Playwright over Selenium for new projects.

**Key extra feature:** You can **intercept network requests** — instead of reading the HTML, you grab the raw JSON that the page fetches from its API. Much cleaner data.

```bash
# Scrapes 10 pages at the same time (parallel)
uv run python 04_playwright/async_scraper.py

# Intercepts the hidden API calls the page makes — grabs JSON directly
uv run python 04_playwright/intercept_network.py

# Hides the fact that Chrome is being controlled by a script
uv run python 04_playwright/stealth_playwright.py
```

**How it connects to your work:** This is exactly what chapter 10 uses. Your LinkedIn scraper is built on Playwright.

---

## Chapter 5 — Async HTTP (`httpx`, `aiohttp`, `curl-cffi`)

**Scraping many URLs at the same time** without a browser. Much faster than doing them one by one.

**The three tools:**

| Tool | Use it when |
|---|---|
| `httpx` | Default choice — simple async HTTP with HTTP/2 |
| `aiohttp` | Need fine control over connections |
| `curl-cffi` | Site uses **Cloudflare** — makes your request look exactly like Chrome at the network level |

```bash
# Shows how much faster async is vs sequential (10x+ speedup demo)
uv run python 05_async_httpx/concurrent_scraper.py

# Passes Cloudflare without a browser
uv run python 05_async_httpx/curl_cffi_tls.py
```

**How it connects to your work:** Your `09_data_storage/pipeline.py` uses `httpx` async to fetch 5 pages at the same time. Same pattern — just plug in your URLs.

---

## Chapter 6 — API-Based Scraping

**The smartest approach** — instead of scraping HTML, find the hidden API the website uses internally and call it directly. You get clean JSON, no HTML parsing needed.

**How to find hidden APIs:** Open Chrome DevTools → Network tab → filter by `Fetch/XHR` → reload the page → look for requests returning JSON.

**The four techniques:**

| File | When to use |
|---|---|
| `reverse_engineer_api.py` | Site loads data via XHR — replicate that call directly |
| `graphql_scraper.py` | Site uses GraphQL (GitHub, Shopify, Yelp) |
| `rss_atom_feeds.py` | News/blog site — always check for RSS feed first |
| `sitemap_crawler.py` | Need all URLs from a site before scraping |

```bash
uv run python 06_api_based/reverse_engineer_api.py
uv run python 06_api_based/rss_atom_feeds.py
uv run python 06_api_based/sitemap_crawler.py
```

**How it connects to your work:** LinkedIn has internal APIs that its mobile app calls. Your Playwright scraper works, but if you found the API endpoint via DevTools, you could skip the browser entirely and just call it with `httpx`.

---

## Chapter 7 — Platform Strategies

**Not code to run — a guide to read.** Each file answers: "I want to scrape X type of site — what's the best approach?"

| File | Answers the question |
|---|---|
| `ecommerce_strategy.py` | How do I scrape Amazon-like product pages? |
| `news_media_strategy.py` | How do I scrape news articles? |
| `social_media_strategy.py` | Which social platforms have APIs? Which should I avoid scraping? |
| `javascript_heavy_strategy.py` | How do I scrape a React/Vue/Angular app? |
| `job_boards_strategy.py` | How do I scrape job listings? |

```bash
# Run any of these to see the strategy + a live demo
uv run python 07_platforms/social_media_strategy.py
uv run python 07_platforms/javascript_heavy_strategy.py
```

**How it connects to your work:** Before starting any new scraping project, run the relevant strategy file. It tells you which chapter's tool to use.

---

## Chapter 8 — Anti-Detection

**Why scrapers get blocked and how to avoid it.** This chapter explains every technique sites use to detect bots, and the counter for each one.

| File | What it does |
|---|---|
| `detection_methods.py` | Shows ALL the ways you can get detected. Run this to check if your own requests look suspicious |
| `header_rotation.py` | Every request looks like a different real browser |
| `proxy_rotation.py` | Every request comes from a different IP address |
| `rate_limiting.py` | Adds human-like delays so you don't hit the server too fast |
| `captcha_handling.py` | What to do when you hit a CAPTCHA |
| `fingerprint_evasion.py` | Makes Playwright's Chrome indistinguishable from a real user's Chrome |

```bash
# Check right now if your requests look like a bot
uv run python 08_anti_detection/detection_methods.py

# See all detection methods + rotate headers properly
uv run python 08_anti_detection/header_rotation.py
```

**How it connects to your work:** Your LinkedIn scraper already uses `playwright-stealth` which applies many of these techniques. If it ever gets blocked, chapter 8 tells you exactly which signal gave it away and how to fix it.

---

## The Full Picture — How All Chapters Connect

```
You want to scrape a website
         │
         ▼
 Does it need login? ──Yes──► Ch.1 form_login  OR  Ch.10 (LinkedIn)
         │
         No
         ▼
 Is content in HTML? ──Yes──► Ch.1 requests + BS4  (simplest, fastest)
         │
         No (JavaScript renders it)
         ▼
 Is there a hidden API? ──Yes──► Ch.6 reverse engineer  (no browser needed)
         │
         No
         ▼
 Use a browser ──────────────► Ch.4 Playwright  (or Ch.3 Selenium)
         │
         ▼
 Getting blocked? ───────────► Ch.8 anti-detection techniques
         │
         ▼
 Scraping 100s of pages? ────► Ch.2 Scrapy  OR  Ch.5 async httpx
         │
         ▼
 Save the data ──────────────► Ch.9 CSV / SQLite / MongoDB / pipeline
```

---

## Quick Reference — Which Chapter for Which Problem

| Problem | Chapter |
|---|---|
| Scrape a simple HTML page | 1 |
| Log into a site before scraping | 1 |
| Scrape an entire website (1000s of pages) | 2 |
| Page needs JavaScript to load content | 3 or 4 |
| Scrape many URLs fast (no browser) | 5 |
| Site is protected by Cloudflare | 5 (`curl-cffi`) |
| Find and use the hidden API behind a site | 6 |
| Scraping news / blogs | 6 (RSS first) |
| Not sure which approach to use | 7 |
| Scraper keeps getting blocked | 8 |
| Save data to CSV / database | 9 |
| Scrape LinkedIn posts | 10 |
