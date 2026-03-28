"""
Strategy: Reverse-engineer hidden APIs (API-first scraping)
Library : requests / httpx
Best for: SPAs (React/Vue/Angular) where content loads via XHR/fetch calls.
Platforms: E-commerce, social feeds, dashboards — anything that loads data async.

WORKFLOW (do this in browser DevTools first):
  1. Open DevTools → Network tab → filter by "Fetch/XHR"
  2. Reload the page and look for JSON responses
  3. Find the API endpoint, copy request headers and payload
  4. Replicate with requests/httpx — no browser needed!

This demo uses jsonplaceholder.typicode.com (free public REST API sandbox).
"""

import requests
from rich import print
from rich.table import Table

BASE = "https://jsonplaceholder.typicode.com"


# ── 1. Basic GET endpoint ─────────────────────────────────────────────────────
def fetch_posts(limit: int = 5) -> list[dict]:
    """GET /posts?_limit=5 — simple paginated endpoint."""
    resp = requests.get(
        f"{BASE}/posts",
        params={"_limit": limit},         # query parameters
        headers={"Accept": "application/json"},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


# ── 2. Pagination via _page / _limit ─────────────────────────────────────────
def paginate_all_posts() -> list[dict]:
    """Paginate through all posts using _page and _limit params."""
    all_posts = []
    page = 1
    per_page = 20

    while True:
        resp = requests.get(
            f"{BASE}/posts",
            params={"_page": page, "_limit": per_page},
            timeout=10,
        )
        resp.raise_for_status()
        batch = resp.json()
        if not batch:
            break
        all_posts.extend(batch)
        print(f"  Page {page}: got {len(batch)} posts")
        page += 1

    return all_posts


# ── 3. Follow nested resource links ──────────────────────────────────────────
def fetch_post_with_comments(post_id: int) -> dict:
    """
    Real APIs expose related resources via sub-paths.
    GET /posts/1        → post data
    GET /posts/1/comments → comments for post 1
    """
    post = requests.get(f"{BASE}/posts/{post_id}", timeout=10).json()
    comments = requests.get(f"{BASE}/posts/{post_id}/comments", timeout=10).json()
    return {"post": post, "comments": comments}


# ── 4. Extracting bearer tokens from page source ──────────────────────────────
def extract_token_from_html(html: str) -> str | None:
    """
    Many SPAs embed the auth token in a <script> tag on first load.
    Pattern: window.AUTH_TOKEN = "eyJ..."
    """
    import re
    match = re.search(r'AUTH_TOKEN\s*=\s*["\']([^"\']+)["\']', html)
    return match.group(1) if match else None


def main():
    print("[bold]1. Fetch 5 posts[/bold]")
    posts = fetch_posts(5)
    table = Table(show_lines=True)
    table.add_column("ID", style="cyan", width=5)
    table.add_column("Title", style="green", max_width=50)
    for p in posts:
        table.add_row(str(p["id"]), p["title"])
    print(table)

    print("\n[bold]2. Paginate all posts[/bold]")
    all_posts = paginate_all_posts()
    print(f"Total posts: [green]{len(all_posts)}[/green]")

    print("\n[bold]3. Post + comments for post #1[/bold]")
    data = fetch_post_with_comments(1)
    print(f"Post title : {data['post']['title']}")
    print(f"Comments   : {len(data['comments'])} replies")


if __name__ == "__main__":
    main()
