"""
Chapter 10 — LinkedIn Post Sanitizer
=====================================
Cleans raw LinkedIn posts (from cookie_auth_scraper.py) for knowledge base ingestion.

What it removes:
  - Personal names and identifiers
  - Hashtags, @mentions, URLs
  - Company branding / marketing language
  - Image references ([image_0.jpg])
  - LinkedIn UI text (Like, Comment, See more)
  - Posts shorter than --min-words (default 15)
  - Duplicate posts

Output:
  sanitized_posts.json  — structured, ready for vector DB / RAG ingestion
  sanitized_posts.txt   — plain text, one post per section separated by ---

Usage:
  uv run python 10_linkedin/sanitize_posts.py \\
      --input  scripts/output/linkedin_20260312_110555/posts.json \\
      --output scripts/output/linkedin_20260312_110555/

  # Keep all posts (no domain filtering):
  uv run python 10_linkedin/sanitize_posts.py --input posts.json --output ./out/

  # Filter to energy-domain posts only (uses an index file):
  uv run python 10_linkedin/sanitize_posts.py \\
      --input posts.json --output ./out/ \\
      --filter-indices 0,1,2,16,17,18
"""

import argparse
import json
import os
import re
from pathlib import Path
from typing import Optional

from rich import print
from rich.table import Table


# ── Patterns that get stripped from every post ────────────────────────────────

REMOVE_PATTERNS = [
    r'#\w+',                          # hashtags
    r'@\w+',                          # @mentions
    r'https?://\S+',                  # URLs
    r'\bLinkedIn\b',
    # Image file references
    r'\[image_\d+\.\w+\]',
    r'\[.*?\.(jpg|jpeg|png|gif|webp|svg)\]',
    # Common personal pronouns in marketing ("Follow me", "DM me")
    r'\bFollow me\b',
    r'\bDM me\b',
    r'\bMessage me\b',
    r'\bConnect with me\b',
    r'\bfollow me\b',
    r'\bmy profile\b',
    r'\bmy page\b',
    # Phone and email
    r'\b\d{10}\b',
    r'\b\d{5}\s?\d{5}\b',
    r'\b[\w.\-]+@[\w.\-]+\.\w+\b',
]

# Lines matching any of these are dropped entirely
SKIP_LINE_PATTERNS = [
    r'^\s*$',
    r'^-{3,}$',
    r'^\s*Image:',
    r'^\s*Photo:',
    r'^\s*\[Image\]',
    r'^\s*See more$',
    r'^\s*…see more$',
    r'^\s*Like\s*$',
    r'^\s*Comment\s*$',
    r'^\s*Repost\s*$',
    r'^\s*Send\s*$',
]


def build_personal_patterns(names: list[str]) -> list[str]:
    """
    Build regex patterns from a list of personal names to remove.
    e.g. ["John Smith", "John"] → [r'\bJohn Smith\b', r'\bJohn\b']
    """
    return [rf'\b{re.escape(name)}\b' for name in names if name]


def sanitize_text(
    text: str,
    extra_remove: list[str] | None = None,
) -> str:
    """
    Clean a single post's text.

    Args:
        text:         Raw post text
        extra_remove: Additional regex patterns to strip (e.g. personal names, company names)
    """
    if not text or not text.strip():
        return ""

    all_patterns = REMOVE_PATTERNS + (extra_remove or [])

    # Apply all removal patterns
    for pattern in all_patterns:
        text = re.sub(pattern, "", text, flags=re.IGNORECASE)

    # Remove image file references
    text = re.sub(r'\[image_\d+\.\w+\]', '', text)

    # Process line by line
    lines = text.split('\n')
    cleaned_lines = []
    for line in lines:
        if any(re.match(p, line.strip()) for p in SKIP_LINE_PATTERNS):
            continue
        line = re.sub(r'\s{2,}', ' ', line).strip()
        if line:
            cleaned_lines.append(line)

    text = '\n'.join(cleaned_lines)

    # Fix grammar artifacts left by removals
    text = re.sub(r'\bAt\s*[,.]', '', text)
    text = re.sub(r'\bat\s*[,.]', '', text)
    text = re.sub(r'\bAt\s*,\s*we\b', 'We', text)
    text = re.sub(r'\bat\s*,\s*we\b', 'we', text)
    text = re.sub(r'\bfrom\s+all\s+of\s+us\s+at\s*\.?\s*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\bfrom\s*\.?\s*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'\s+([,.])', r'\1', text)        # "word ," → "word,"
    text = re.sub(r'([,.])\s*([,.])', r'\1', text)  # ",," → ","
    text = re.sub(r'\(\s*\)', '', text)              # "()" → ""
    text = re.sub(r'\n{3,}', '\n\n', text)           # max 2 blank lines

    return text.strip()


def is_too_short(text: str, min_words: int = 15) -> bool:
    return len(text.split()) < min_words


def deduplicate(posts: list[dict], fingerprint_chars: int = 100) -> tuple[list[dict], int]:
    """Deduplicate posts by first N characters. Returns (deduped, num_removed)."""
    seen: set[str] = set()
    result: list[dict] = []
    for post in posts:
        fp = post["text"][:fingerprint_chars].strip()
        if fp not in seen:
            seen.add(fp)
            result.append(post)
    return result, len(posts) - len(result)


def run_sanitizer(
    input_path: str,
    output_dir: str,
    min_words: int = 15,
    filter_indices: set[int] | None = None,
    personal_names: list[str] | None = None,
    company_names: list[str] | None = None,
    topic_tag: str = "general",
    source_tag: str = "linkedin",
) -> dict:
    """
    Main sanitizer logic.

    Args:
        input_path:     Path to posts.json from cookie_auth_scraper.py
        output_dir:     Where to write sanitized_posts.json and .txt
        min_words:      Drop posts shorter than this many words
        filter_indices: If provided, only keep posts at these indices
        personal_names: Names to strip from all posts (e.g. ["John Smith"])
        company_names:  Company/brand names to strip (e.g. ["Acme Corp"])
        topic_tag:      Tag to add to each post (e.g. "electricity_energy")
        source_tag:     Source identifier for KB ingestion

    Returns:
        Summary stats dict
    """
    with open(input_path, encoding="utf-8") as f:
        data = json.load(f)

    posts = data["posts"]
    total = len(posts)
    print(f"[bold]Input:[/bold] {total} posts from {input_path}")

    # Optional index filter (e.g. pre-classified by LLM)
    if filter_indices is not None:
        posts = [posts[i] for i in sorted(filter_indices) if i < len(posts)]
        print(f"[cyan]After index filter: {len(posts)} posts[/cyan]")

    # Build extra removal patterns
    extra_patterns: list[str] = []
    for name in (personal_names or []):
        extra_patterns.append(rf'\b{re.escape(name)}\b')
    for company in (company_names or []):
        extra_patterns.append(rf'\b{re.escape(company)}\b')

    # Sanitize
    sanitized: list[dict] = []
    stats = {"skipped_empty": 0, "skipped_short": 0}

    for post in posts:
        clean = sanitize_text(post.get("text", ""), extra_remove=extra_patterns)

        if not clean:
            stats["skipped_empty"] += 1
            continue
        if is_too_short(clean, min_words):
            stats["skipped_short"] += 1
            continue

        sanitized.append({
            "text":     clean,
            "source":   source_tag,
            "topic":    topic_tag,
            "page_url": post.get("source_url", ""),
        })

    # Deduplicate
    sanitized, dupes = deduplicate(sanitized)
    stats["duplicates_removed"] = dupes
    stats["final_count"] = len(sanitized)
    stats["total_input"] = total

    # Write JSON
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    json_path = out / "sanitized_posts.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({
            "source":       source_tag,
            "sanitized_at": data.get("scraped_at", ""),
            "count":        len(sanitized),
            "posts":        sanitized,
        }, f, indent=2, ensure_ascii=False)

    # Write plain text (separator format for easy reading)
    txt_path = out / "sanitized_posts.txt"
    with open(txt_path, "w", encoding="utf-8") as f:
        for post in sanitized:
            f.write(post["text"])
            f.write("\n\n---\n\n")

    return stats


def _parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Sanitize LinkedIn posts for KB ingestion")
    parser.add_argument("--input",  required=True, help="Path to posts.json")
    parser.add_argument("--output", required=True, help="Output directory")
    parser.add_argument("--min-words", type=int, default=15,
                        help="Drop posts shorter than this many words (default: 15)")
    parser.add_argument("--filter-indices", default=None,
                        help="Comma-separated post indices to keep (e.g. 0,1,5,10)")
    parser.add_argument("--personal-names", default="",
                        help="Comma-separated names to strip (e.g. 'John Smith,John')")
    parser.add_argument("--company-names", default="",
                        help="Comma-separated company names to strip (e.g. 'Acme Corp')")
    parser.add_argument("--topic", default="general",
                        help="Topic tag for KB entries (default: general)")
    parser.add_argument("--source", default="linkedin",
                        help="Source tag for KB entries (default: linkedin)")
    return parser.parse_args(argv)


def main(argv=None):
    args = _parse_args(argv)

    filter_indices = None
    if args.filter_indices:
        filter_indices = {int(x.strip()) for x in args.filter_indices.split(",")}

    personal_names = [n.strip() for n in args.personal_names.split(",") if n.strip()]
    company_names  = [n.strip() for n in args.company_names.split(",") if n.strip()]

    stats = run_sanitizer(
        input_path=args.input,
        output_dir=args.output,
        min_words=args.min_words,
        filter_indices=filter_indices,
        personal_names=personal_names,
        company_names=company_names,
        topic_tag=args.topic,
        source_tag=args.source,
    )

    # Summary table
    table = Table(title="Sanitization Summary", show_lines=True)
    table.add_column("Metric", style="cyan")
    table.add_column("Count", style="green")
    table.add_row("Total input posts",    str(stats["total_input"]))
    table.add_row("Skipped (empty)",      str(stats["skipped_empty"]))
    table.add_row("Skipped (too short)",  str(stats["skipped_short"]))
    table.add_row("Duplicates removed",   str(stats["duplicates_removed"]))
    table.add_row("Final clean posts",    str(stats["final_count"]))
    print(table)

    out = Path(args.output)
    print(f"\n[green]Outputs:[/green]")
    print(f"  {out / 'sanitized_posts.json'}")
    print(f"  {out / 'sanitized_posts.txt'}")


if __name__ == "__main__":
    main()
