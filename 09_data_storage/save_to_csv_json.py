"""
Data Storage: CSV and JSON/JSONL output
Libraries: pandas, json (stdlib), csv (stdlib)
"""

import csv
import json
import re
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup
from rich import print

HEADERS = {"User-Agent": "Mozilla/5.0 Chrome/124.0"}


def get_sample_data() -> list[dict]:
    resp = requests.get("https://books.toscrape.com", headers=HEADERS, timeout=15)
    soup = BeautifulSoup(resp.text, "lxml")
    books = []
    for a in soup.select("article.product_pod"):
        price_text = a.select_one("p.price_color").text.strip()
        books.append({
            "title": a.h3.a["title"],
            "price": price_text,
            "price_float": float(re.sub(r"[^\d.]", "", price_text)),
            "rating": a.p["class"][1],
            "url": f"https://books.toscrape.com/{a.h3.a['href'].replace('../', '')}",
        })
    return books


# ── pandas CSV ────────────────────────────────────────────────────────────────
def save_csv_pandas(records: list[dict], filepath: str):
    df = pd.DataFrame(records)
    df.drop_duplicates(subset=["url"], inplace=True)  # deduplicate
    df.to_csv(filepath, index=False, encoding="utf-8")
    print(f"[green]pandas CSV: {len(df)} rows → {filepath}[/green]")


# ── pandas JSON ───────────────────────────────────────────────────────────────
def save_json_pandas(records: list[dict], filepath: str):
    df = pd.DataFrame(records)
    df.to_json(filepath, orient="records", indent=2, force_ascii=False)
    print(f"[green]pandas JSON: {len(df)} rows → {filepath}[/green]")


# ── JSONL (streaming / large datasets) ───────────────────────────────────────
def save_jsonl(records: list[dict], filepath: str, append: bool = False):
    """One JSON object per line — best for large datasets (can stream/append)."""
    mode = "a" if append else "w"
    with open(filepath, mode, encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"[green]JSONL: {len(records)} records → {filepath}[/green]")


# ── csv.DictWriter (memory-efficient, no pandas) ─────────────────────────────
def save_csv_incremental(records: list[dict], filepath: str):
    """
    Write CSV without loading all data into memory.
    Automatically adds header if file doesn't exist.
    Use for streaming/incremental writes during long crawls.
    """
    path = Path(filepath)
    write_header = not path.exists() or path.stat().st_size == 0

    with open(filepath, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        if write_header:
            writer.writeheader()
        writer.writerows(records)
    print(f"[green]CSV incremental: appended {len(records)} rows → {filepath}[/green]")


def main():
    print("[bold]Fetching sample data...[/bold]")
    books = get_sample_data()
    print(f"Got {len(books)} books\n")

    save_csv_pandas(books, "books_pandas.csv")
    save_json_pandas(books, "books_pandas.json")
    save_jsonl(books, "books.jsonl")
    save_csv_incremental(books[:5], "books_incremental.csv")

    # Show deduplication
    books_with_dup = books + books[:3]  # artificially add duplicates
    df = pd.DataFrame(books_with_dup)
    before = len(df)
    df.drop_duplicates(subset=["url"], inplace=True)
    print(f"\n[cyan]Deduplication: {before} → {len(df)} rows (removed {before - len(df)} dupes)[/cyan]")


if __name__ == "__main__":
    main()
