"""
Chapter 10 — LinkedIn Post Scraper (li_at Cookie Authentication)
================================================================
Scrapes ALL posts from a LinkedIn company page or personal profile feed.
Downloads images and documents as local files.

Authentication options:
  --cookie  : paste your li_at session cookie (from browser DevTools)
  --cdp     : connect to your already-open Chrome via DevTools Protocol

How to get your li_at cookie:
  Chrome → F12 → Application → Cookies → linkedin.com → copy "li_at" value

Usage:
  uv run python 10_linkedin/cookie_auth_scraper.py --cookie "AQEDAx..."
  uv run python 10_linkedin/cookie_auth_scraper.py --cookie "..." -v
  uv run python 10_linkedin/cookie_auth_scraper.py --cdp -v

  # Custom URLs and output dir:
  uv run python 10_linkedin/cookie_auth_scraper.py \\
      --cookie "AQEDAx..." \\
      --urls "https://www.linkedin.com/company/yourcompany/posts/?feedView=all" \\
             "https://www.linkedin.com/in/someprofile/recent-activity/all/" \\
      --out my_output_folder/
"""

import argparse
import asyncio
import hashlib
import json
import logging
import random
import re
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Set

import aiohttp
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError
from playwright_stealth import Stealth

log = logging.getLogger("linkedin_scraper")

# ── CSS selectors for LinkedIn's DOM ─────────────────────────────────────────
# LinkedIn changes class names frequently — multiple fallbacks per element.

POST_CONTAINER_SELECTORS = [
    "div[data-urn*='activity']",
    "div.feed-shared-update-v2",
    "div.occludable-update",
    "div[data-id]",
    "article",
]

POST_TEXT_SELECTORS = [
    "div.update-components-text",
    "div.feed-shared-update-v2__description-wrapper",
    "div.update-components-update-v2__commentary",
    "div.feed-shared-text",
    "span.break-words",
]

IMAGE_SELECTORS = [
    "img.update-components-image__image",
    "img.feed-shared-image__image",
    "img.update-components-image__image--scale",
    "div.update-components-image img",
    "div.feed-shared-image img",
]

SEE_MORE_SELECTORS = [
    "button.feed-shared-inline-show-more-text__see-more-less-toggle",
    "button[aria-label*='see more']",
    "button[aria-label*='See more']",
    "button.see-more",
    "span.feed-shared-inline-show-more-text__see-more-less-toggle",
]

# Image URLs containing these strings are UI assets, not post images
EXCLUDED_IMAGE_PATTERNS = [
    "/profile-displayphoto", "/aero-v1/", "/company-logo",
    "/shrink_", "static.licdn.com/aero", "data:", "/nav/",
    "/badge/", "/icon/", "1x1", "tracking",
]


# ── Text helpers ──────────────────────────────────────────────────────────────

def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _text_hash(text: str) -> str:
    return hashlib.md5(text.encode()).hexdigest()[:12]


async def _random_delay(lo: float = 0.5, hi: float = 1.5):
    await asyncio.sleep(random.uniform(lo, hi))


# ── Image URL helpers ─────────────────────────────────────────────────────────

def _is_excluded_image(url: str) -> bool:
    url_lower = url.lower()
    return any(pat in url_lower for pat in EXCLUDED_IMAGE_PATTERNS)


def _upgrade_image_quality(url: str) -> str:
    """Replace LinkedIn's resized image URLs with the highest available resolution."""
    url = re.sub(r"feedshare-shrink_\d+", "feedshare-shrink_2048", url)
    url = re.sub(r"shrink_\d+_\d+", "shrink_2048_2048", url)
    return url


def _safe_filename(url: str, index: int, ext: str) -> str:
    url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
    return f"{index:03d}_{url_hash}{ext}"


def _guess_ext(url: str, fallback: str = ".jpg") -> str:
    path = urllib.parse.urlparse(url).path.lower()
    for ext in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg",
                ".pdf", ".doc", ".docx", ".pptx", ".xlsx"):
        if ext in path:
            return ext
    return fallback


# ── File download ─────────────────────────────────────────────────────────────

async def _download_file(session: aiohttp.ClientSession, url: str, dest: Path) -> bool:
    try:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as resp:
            if resp.status != 200:
                return False
            content = await resp.read()
            if len(content) < 100:   # skip tracking pixels
                return False
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
            return True
    except Exception as e:
        log.warning("Download error %s: %s", url, e)
        return False


async def _download_all_media(posts: List[dict], output_dir: Path):
    """Download all images + documents referenced in posts. Updates paths in-place."""
    images_dir = output_dir / "images"
    docs_dir   = output_dir / "documents"
    img_count = doc_count = 0

    async with aiohttp.ClientSession() as session:
        for post in posts:
            local_images = []
            for img_url in post.pop("image_urls", []):
                img_count += 1
                dest = images_dir / _safe_filename(img_url, img_count, _guess_ext(img_url, ".jpg"))
                if await _download_file(session, img_url, dest):
                    local_images.append(str(dest.relative_to(output_dir)))
                await _random_delay(0.2, 0.5)
            post["images"] = local_images

            local_docs = []
            for doc_url in post.pop("document_urls", []):
                doc_count += 1
                dest = docs_dir / _safe_filename(doc_url, doc_count, _guess_ext(doc_url, ".pdf"))
                if await _download_file(session, doc_url, dest):
                    local_docs.append(str(dest.relative_to(output_dir)))
                await _random_delay(0.2, 0.5)
            post["documents"] = local_docs

    log.info("Downloaded %d images, %d documents", img_count, doc_count)


# ── DOM helpers ───────────────────────────────────────────────────────────────

async def _first_text(el, selectors: List[str]) -> str:
    for sel in selectors:
        try:
            node = await el.query_selector(sel)
            if node:
                txt = _normalize_text(await node.inner_text())
                if txt:
                    return txt
        except Exception:
            continue
    return ""


async def _all_attrs(el, selectors: List[str], attr: str) -> List[str]:
    seen: Set[str] = set()
    vals: List[str] = []
    for sel in selectors:
        try:
            for node in await el.query_selector_all(sel):
                val = (await node.get_attribute(attr) or "").strip()
                if val and val not in seen:
                    seen.add(val)
                    vals.append(val)
        except Exception:
            continue
    return vals


# ── Post extraction ───────────────────────────────────────────────────────────

async def _extract_post(el, source_url: str) -> dict:
    post_id = (
        await el.get_attribute("data-urn")
        or await el.get_attribute("data-id")
        or await el.get_attribute("data-entity-urn")
        or ""
    )

    text = await _first_text(el, POST_TEXT_SELECTORS)

    # Collect image URLs — prefer data-delayed-url (original res), then srcset, then src
    image_urls_raw: List[str] = []
    image_urls_raw.extend(await _all_attrs(el, IMAGE_SELECTORS, "data-delayed-url"))

    for sel in IMAGE_SELECTORS:
        try:
            for node in await el.query_selector_all(sel):
                srcset = (await node.get_attribute("srcset") or "").strip()
                if srcset:
                    parts = [s.strip().split()[0] for s in srcset.split(",") if s.strip()]
                    if parts:
                        image_urls_raw.append(parts[-1])   # last = highest resolution
        except Exception:
            continue

    image_urls_raw.extend(await _all_attrs(el, IMAGE_SELECTORS, "src"))

    # Deduplicate + filter + upgrade resolution
    seen_imgs: Set[str] = set()
    image_urls: List[str] = []
    for u in image_urls_raw:
        upgraded = _upgrade_image_quality(u)
        if upgraded not in seen_imgs and not _is_excluded_image(upgraded):
            seen_imgs.add(upgraded)
            image_urls.append(upgraded)

    # Document links (LinkedIn stores docs as /document/ or /docs/ URLs)
    all_links = await _all_attrs(el, ["a[href]"], "href")
    doc_links = [
        u for u in all_links
        if any(kw in u for kw in ("document", "docs", "doc")) and "linkedin.com" in u
    ]

    return {
        "_id":          post_id,
        "text":         text,
        "image_urls":   image_urls,
        "document_urls": list(dict.fromkeys(doc_links)),
        "source_url":   source_url,
    }


# ── "See more" expansion ──────────────────────────────────────────────────────

async def _expand_see_more(page) -> int:
    """Click all visible 'See more' buttons to reveal full post text."""
    expanded = 0
    for sel in SEE_MORE_SELECTORS:
        try:
            for btn in await page.query_selector_all(sel):
                if await btn.is_visible():
                    await _random_delay(0.2, 0.6)
                    await btn.click()
                    expanded += 1
        except Exception:
            continue
    if expanded:
        await _random_delay(0.5, 1.0)
    return expanded


# ── Scroll loop ───────────────────────────────────────────────────────────────

async def _scroll_and_collect(page, max_time_sec: int = 600) -> List[dict]:
    """
    Scroll the page until no new posts appear.
    Stops after 6 consecutive scrolls with no new content (end of feed).
    """
    collected: List[dict] = []
    seen_keys: Set[str]   = set()
    stale_rounds = 0
    start_time = time.monotonic()
    container_sel = ", ".join(POST_CONTAINER_SELECTORS)
    scroll_num = 0

    while True:
        scroll_num += 1

        if time.monotonic() - start_time > max_time_sec:
            log.info("Time limit reached (%ds)", max_time_sec)
            break

        await _expand_see_more(page)

        for el in await page.query_selector_all(container_sel):
            try:
                data = await _extract_post(el, page.url)
            except Exception:
                continue

            key = data["_id"] or (_text_hash(data["text"]) if data.get("text") else "")
            if not key or key in seen_keys:
                continue
            seen_keys.add(key)
            collected.append(data)

        prev_count = len(collected)

        # Scroll a random amount (human-like)
        await page.evaluate(f"window.scrollBy(0, {random.randint(600, 1000)})")
        await _random_delay(1.5, 3.5)

        # Click "Show more results" if present
        try:
            show_more = await page.query_selector(
                "button.scaffold-finite-scroll__load-button, "
                "button[aria-label*='Show more']"
            )
            if show_more and await show_more.is_visible():
                await _random_delay(0.3, 0.8)
                await show_more.click()
                await _random_delay(1.0, 2.0)
        except Exception:
            pass

        new_count = len(collected)
        if new_count == prev_count:
            stale_rounds += 1
        else:
            stale_rounds = 0
            log.info("Collected %d posts (scroll #%d)", new_count, scroll_num)

        if stale_rounds >= 6:
            log.info("End of feed reached after %d stale scrolls", stale_rounds)
            break

    return collected


# ── Navigation ────────────────────────────────────────────────────────────────

async def _navigate(page, url: str, retries: int = 2) -> bool:
    for attempt in range(retries + 1):
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
            if "/login" in page.url or "/authwall" in page.url:
                log.warning("Redirected to login — session may have expired")
                return False
            return True
        except PlaywrightTimeoutError:
            if attempt < retries:
                log.warning("Timeout (attempt %d/%d) — retrying: %s", attempt + 1, retries + 1, url)
                await _random_delay(2.0, 4.0)
            else:
                log.error("Navigation failed after %d attempts: %s", retries + 1, url)
    return False


# ── Browser context setup ─────────────────────────────────────────────────────

async def _context_from_cookie(p, li_at: str, headless: bool):
    """Create a browser context pre-authenticated with li_at cookie."""
    browser = await p.chromium.launch(
        headless=headless,
        channel="chrome",
        args=[
            "--disable-blink-features=AutomationControlled",
            "--no-first-run",
            "--no-default-browser-check",
        ],
        ignore_default_args=["--enable-automation"],
    )
    context = await browser.new_context(
        viewport={"width": 1920, "height": 1080},
        locale="en-US",
        timezone_id="Asia/Kolkata",
    )
    await context.add_cookies([{
        "name":     "li_at",
        "value":    li_at,
        "domain":   ".linkedin.com",
        "path":     "/",
        "httpOnly": True,
        "secure":   True,
        "sameSite": "None",
    }])
    return browser, context


async def _context_from_cdp(p):
    """
    Attach to your already-open Chrome browser via Chrome DevTools Protocol.
    Launch Chrome first:
      macOS: open -a "Google Chrome" --args --remote-debugging-port=9222
      Linux: google-chrome --remote-debugging-port=9222
    """
    browser = await p.chromium.connect_over_cdp("http://localhost:9222")
    context = browser.contexts[0]
    return browser, context


# ── Main scrape entry point ───────────────────────────────────────────────────

async def scrape_urls(
    urls: List[str],
    output_dir: Path,
    headless: bool = False,
    li_at_cookie: Optional[str] = None,
    use_cdp: bool = False,
) -> List[dict]:
    """
    Scrape posts from one or more LinkedIn URLs.

    Args:
        urls:         LinkedIn company posts or profile activity URLs
        output_dir:   Where to save posts.json + images/ + documents/
        headless:     Run browser headless (False recommended — less detectable)
        li_at_cookie: LinkedIn session cookie value
        use_cdp:      Connect to already-open Chrome instead

    Returns:
        List of post dicts with text, images, documents, source_url
    """
    stealth = Stealth()

    async with stealth.use_async(async_playwright()) as p:
        if use_cdp:
            browser, context = await _context_from_cdp(p)
        elif li_at_cookie:
            browser, context = await _context_from_cookie(p, li_at_cookie, headless)
        else:
            raise ValueError("Provide either --cookie or --cdp to authenticate.")

        page = await context.new_page()
        all_posts: List[dict] = []

        for url in urls:
            log.info("Scraping: %s", url)

            if not await _navigate(page, url):
                continue

            try:
                await page.wait_for_selector(
                    ", ".join(POST_CONTAINER_SELECTORS), timeout=15_000
                )
            except PlaywrightTimeoutError:
                log.warning("No posts found (or page blocked) for %s", url)
                continue

            await _random_delay(1.0, 2.0)
            posts = await _scroll_and_collect(page)
            all_posts.extend(posts)
            log.info("Got %d posts from %s", len(posts), url)

            if len(urls) > 1:
                await _random_delay(2.0, 4.0)

        await browser.close()

    if all_posts:
        log.info("Downloading media for %d posts...", len(all_posts))
        await _download_all_media(all_posts, output_dir)

    # Final clean output shape
    return [
        {
            "text":       p.get("text", ""),
            "images":     p.get("images", []),
            "documents":  p.get("documents", []),
            "source_url": p.get("source_url", ""),
        }
        for p in all_posts
    ]


# ── CLI ───────────────────────────────────────────────────────────────────────

def _parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Scrape all LinkedIn posts and download media.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python 10_linkedin/cookie_auth_scraper.py --cookie "AQEDAx..."
  python 10_linkedin/cookie_auth_scraper.py --cookie "..." --headless -v
  python 10_linkedin/cookie_auth_scraper.py --cdp -v
  python 10_linkedin/cookie_auth_scraper.py --cookie "..." \\
      --urls "https://www.linkedin.com/company/yourco/posts/?feedView=all"
""",
    )
    auth = parser.add_mutually_exclusive_group(required=True)
    auth.add_argument("--cookie", metavar="LI_AT",
                      help="li_at cookie value from browser DevTools")
    auth.add_argument("--cdp", action="store_true",
                      help="Connect to Chrome on localhost:9222")

    parser.add_argument("--urls", nargs="+", required=True,
                        help="One or more LinkedIn URLs to scrape. "
                             "e.g. https://www.linkedin.com/company/yourcompany/posts/?feedView=all")

    parser.add_argument("--headless", action="store_true",
                        help="Run browser headless (less stealthy)")
    parser.add_argument("--out", default=None,
                        help="Output directory (default: auto-timestamped)")
    parser.add_argument("--verbose", "-v", action="store_true")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = _parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )

    if args.out:
        output_dir = Path(args.out)
    else:
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        output_dir = Path(f"scripts/output/linkedin_{ts}")
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        posts = asyncio.run(scrape_urls(
            urls=args.urls,
            output_dir=output_dir,
            headless=args.headless,
            li_at_cookie=args.cookie,
            use_cdp=args.cdp,
        ))
    except Exception as e:
        log.error("Scraping failed: %s", e)
        return 1

    json_path = output_dir / "posts.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({
            "scraped_at": datetime.now(timezone.utc).isoformat(),
            "count":      len(posts),
            "posts":      posts,
        }, f, ensure_ascii=False, indent=2)

    log.info("Saved %d posts → %s", len(posts), output_dir)
    log.info("  JSON:      %s", json_path)
    log.info("  Images:    %s/images/", output_dir)
    log.info("  Documents: %s/documents/", output_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
