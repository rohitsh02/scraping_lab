"""
Platform Strategy: Social Media
Libraries: praw (Reddit), tweepy (Twitter/X), instaloader (Instagram)

WHY SOCIAL MEDIA IS THE HARDEST CATEGORY:
  - Aggressive bot detection (behavioral analysis, device fingerprinting)
  - Strict rate limits enforced at API and infrastructure levels
  - Legal risks: GDPR, CCPA, Terms of Service violations (hiQ v. LinkedIn)
  - Frequent anti-scraping updates

RECOMMENDED APPROACH: Use official APIs where available.
  They're rate-limited but reliable, legal, and won't get you banned.

PLATFORMS:
  Reddit   → PRAW library (official API wrapper) — RECOMMENDED
  Twitter  → tweepy (official API v2) — free tier very limited
  Instagram → instaloader (public profiles only) — unofficial, use carefully
  LinkedIn  → DO NOT scrape. Official API only. Strict legal enforcement.
  Facebook  → Graph API only. HTML scraping actively blocked.
"""

from rich import print
from rich.table import Table
from rich.panel import Panel


# ── Reddit via PRAW ──────────────────────────────────────────────────────────
def reddit_demo():
    """
    PRAW wraps the official Reddit API.
    Free tier: 60 requests/minute, no authentication needed for public data.

    Setup:
      1. Create a Reddit app: https://www.reddit.com/prefs/apps
      2. Get client_id and client_secret
      3. pip install praw  (already in requirements)
    """
    print(Panel("[bold cyan]Reddit via PRAW[/bold cyan]"))

    try:
        import praw

        # Read-only mode for public data (no login needed)
        reddit = praw.Reddit(
            client_id="YOUR_CLIENT_ID",
            client_secret="YOUR_CLIENT_SECRET",
            user_agent="scraping_lab/1.0 by u/your_username",
        )

        # Top posts from r/Python
        subreddit = reddit.subreddit("Python")
        posts = []
        for post in subreddit.hot(limit=10):
            posts.append({
                "title": post.title,
                "score": post.score,
                "comments": post.num_comments,
                "url": post.url,
                "author": str(post.author),
            })

        table = Table(title="r/Python Hot Posts", show_lines=True)
        table.add_column("Title", style="cyan", max_width=50)
        table.add_column("Score", style="green", width=8)
        table.add_column("Comments", width=10)
        for p in posts:
            table.add_row(p["title"], str(p["score"]), str(p["comments"]))
        print(table)

    except Exception as e:
        print(f"[yellow]PRAW demo requires valid credentials: {e}[/yellow]")
        print("[dim]Set client_id and client_secret above to run[/dim]")


# ── Twitter/X via tweepy ──────────────────────────────────────────────────────
def twitter_demo():
    """
    tweepy wraps the official Twitter API v2.
    Free tier: 15 req / 15 min for search. Very limited.
    Basic tier ($100/month): 10,000 tweets/month.

    Setup: https://developer.twitter.com/en/portal/dashboard
    """
    print(Panel("[bold cyan]Twitter/X via tweepy[/bold cyan]"))

    try:
        import tweepy

        client = tweepy.Client(bearer_token="YOUR_BEARER_TOKEN")

        # Search recent tweets (free tier: last 7 days)
        response = client.search_recent_tweets(
            query="python web scraping",
            max_results=10,
            tweet_fields=["created_at", "author_id", "public_metrics"],
        )

        if response.data:
            for tweet in response.data:
                print(f"  [{tweet.public_metrics['like_count']} ❤] {tweet.text[:80]}")

    except Exception as e:
        print(f"[yellow]tweepy demo requires valid bearer token: {e}[/yellow]")

    print("""
[bold]Twitter Rate Limits (Free Tier):[/bold]
  Search: 1 req / 15 min
  Tweets: 500k reads / month
  Posts : 1,500 posts / month
→ For data collection at scale, upgrade to Basic ($100/month) or use third-party datasets.
""")


# ── Instagram via instaloader ─────────────────────────────────────────────────
def instagram_demo():
    """
    instaloader: unofficial library for public Instagram profiles.
    WARNING: Against Instagram ToS. Use only for your own account or with permission.
    Instagram actively blocks scrapers — login may be required for many profiles.
    """
    print(Panel("[bold cyan]Instagram via instaloader[/bold cyan]"))

    try:
        import instaloader

        L = instaloader.Instaloader()

        # Fetch public profile metadata (no login needed for basic info)
        profile = instaloader.Profile.from_username(L.context, "python")
        print(f"Username    : {profile.username}")
        print(f"Followers   : {profile.followers:,}")
        print(f"Following   : {profile.followees:,}")
        print(f"Posts       : {profile.mediacount:,}")
        print(f"Biography   : {profile.biography[:100]}")

    except Exception as e:
        print(f"[yellow]instaloader: {e}[/yellow]")
        print("[dim]Instagram requires login for most profile data[/dim]")


# ── Platform comparison table ─────────────────────────────────────────────────
def show_platform_comparison():
    table = Table(title="Social Media Scraping Comparison", show_lines=True)
    table.add_column("Platform", style="cyan", width=12)
    table.add_column("Best Method", style="green", max_width=25)
    table.add_column("Rate Limit", style="yellow", max_width=22)
    table.add_column("Legal Risk", style="red", width=12)
    table.add_column("Difficulty", width=12)

    rows = [
        ("Reddit",    "PRAW (official API)",         "60 req/min (free)",     "Low",     "Easy"),
        ("Twitter/X", "tweepy (API v2)",              "500k/month (free)",     "Low",     "Easy"),
        ("Instagram", "instaloader (unofficial)",     "Variable, often banned","Medium",  "Medium"),
        ("LinkedIn",  "Official API only",            "Strict, approval req.", "VERY HIGH","Hard"),
        ("Facebook",  "Graph API only",               "200 calls/hour/user",   "High",    "Hard"),
        ("TikTok",    "Research API (academics only)","Limited",               "High",    "Hard"),
        ("YouTube",   "YouTube Data API v3",          "10k units/day (free)",  "Low",     "Easy"),
    ]
    for r in rows:
        table.add_row(*r)
    print(table)


if __name__ == "__main__":
    show_platform_comparison()
    print()
    reddit_demo()
    print()
    twitter_demo()
    print()
    instagram_demo()
