"""
Strategy: GraphQL API Scraping
Library : requests, pandas
Best for: Sites that expose a GraphQL endpoint (GitHub, Shopify, Yelp, etc.)

GraphQL differences from REST:
  - Single endpoint (e.g. /graphql or /api/graphql)
  - Always POST with JSON body containing a "query" field
  - You ask for exactly the fields you want → no over/under-fetching
  - Pagination uses cursor-based (after: "cursor_string") pattern

This demo uses the GitHub public GraphQL API.
Set GITHUB_TOKEN env var for authenticated requests (higher rate limits).
Anonymous: 60 req/hour. Authenticated: 5,000 req/hour.
"""

import os

import requests
from rich import print
from rich.table import Table

GITHUB_GRAPHQL = "https://api.github.com/graphql"

# Load token from environment (set: export GITHUB_TOKEN=ghp_...)
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")

HEADERS = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {GITHUB_TOKEN}" if GITHUB_TOKEN else "",
    "User-Agent": "scraping-lab/1.0",
}


def graphql_query(query: str, variables: dict = None) -> dict:
    """Execute a GraphQL query and return the response data."""
    payload = {"query": query}
    if variables:
        payload["variables"] = variables

    resp = requests.post(GITHUB_GRAPHQL, json=payload, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    result = resp.json()

    if "errors" in result:
        raise RuntimeError(f"GraphQL errors: {result['errors']}")

    return result.get("data", {})


# ── Query 1: Simple repo info ─────────────────────────────────────────────────
REPO_QUERY = """
query GetRepo($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) {
    name
    description
    stargazerCount
    forkCount
    primaryLanguage { name }
    licenseInfo { name }
    createdAt
    updatedAt
  }
}
"""

# ── Query 2: Paginated list of issues ─────────────────────────────────────────
ISSUES_QUERY = """
query GetIssues($owner: String!, $name: String!, $first: Int!, $after: String) {
  repository(owner: $owner, name: $name) {
    issues(first: $first, after: $after, states: OPEN, orderBy: {field: CREATED_AT, direction: DESC}) {
      pageInfo {
        hasNextPage
        endCursor
      }
      nodes {
        number
        title
        createdAt
        author { login }
        labels(first: 5) {
          nodes { name }
        }
      }
    }
  }
}
"""

# ── Query 3: Introspection (discover available types) ─────────────────────────
INTROSPECTION_QUERY = """
{
  __schema {
    types {
      name
      kind
    }
  }
}
"""


def fetch_repo_info(owner: str, repo: str) -> dict:
    return graphql_query(REPO_QUERY, {"owner": owner, "name": repo})


def fetch_all_issues(owner: str, repo: str, per_page: int = 10) -> list[dict]:
    """Paginate through all open issues using GraphQL cursor pagination."""
    all_issues = []
    cursor = None

    while True:
        data = graphql_query(
            ISSUES_QUERY,
            {"owner": owner, "name": repo, "first": per_page, "after": cursor},
        )
        issues_data = data["repository"]["issues"]
        all_issues.extend(issues_data["nodes"])

        page_info = issues_data["pageInfo"]
        if not page_info["hasNextPage"]:
            break
        cursor = page_info["endCursor"]
        print(f"  [dim]Fetched {len(all_issues)} issues so far...[/dim]")

        if len(all_issues) >= 30:   # limit for demo
            break

    return all_issues


def main():
    if not GITHUB_TOKEN:
        print("[yellow]No GITHUB_TOKEN set — using anonymous (60 req/hour limit)[/yellow]")
        print("[dim]Set it: export GITHUB_TOKEN=ghp_your_token[/dim]\n")

    owner, repo = "python", "cpython"

    # Repo info
    print(f"[bold]Fetching repo info: {owner}/{repo}[/bold]")
    try:
        data = fetch_repo_info(owner, repo)
        r = data["repository"]
        table = Table(show_lines=True)
        table.add_column("Field", style="cyan")
        table.add_column("Value", style="green")
        for k, v in r.items():
            if isinstance(v, dict):
                v = v.get("name", str(v))
            table.add_row(k, str(v))
        print(table)

        # Issues with pagination
        print(f"\n[bold]Fetching open issues (max 30)...[/bold]")
        issues = fetch_all_issues(owner, repo, per_page=10)

        itable = Table(title=f"Open Issues — {owner}/{repo}", show_lines=True)
        itable.add_column("#", style="cyan", width=6)
        itable.add_column("Title", style="white", max_width=55)
        itable.add_column("Author", style="green", width=15)
        itable.add_column("Labels", style="yellow", max_width=20)
        for issue in issues[:10]:
            labels = ", ".join(l["name"] for l in issue.get("labels", {}).get("nodes", []))
            itable.add_row(
                str(issue["number"]),
                issue["title"],
                issue.get("author", {}).get("login", "?") if issue.get("author") else "?",
                labels,
            )
        print(itable)

    except Exception as e:
        print(f"[red]GraphQL request failed: {e}[/red]")
        if not GITHUB_TOKEN:
            print("[yellow]Anonymous requests may be rate-limited. Set GITHUB_TOKEN.[/yellow]")


if __name__ == "__main__":
    main()
