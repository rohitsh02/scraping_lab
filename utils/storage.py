"""
Shared storage helpers: JSONL, SQLAlchemy engine factory, MongoDB collection factory.
"""

import json
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, Engine
from pymongo import MongoClient
from pymongo.collection import Collection


# ── JSONL ─────────────────────────────────────────────────────────────────────
def save_jsonl(records: list[dict], filepath: str | Path, append: bool = False) -> None:
    """Write a list of dicts to a JSONL file (one JSON object per line)."""
    mode = "a" if append else "w"
    with open(filepath, mode, encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def load_jsonl(filepath: str | Path) -> Generator[dict, None, None]:
    """Lazily read a JSONL file line by line — memory-efficient for large files."""
    with open(filepath, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


# ── Deduplication ─────────────────────────────────────────────────────────────
def deduplicate(records: list[dict], key: str) -> list[dict]:
    """Remove duplicate dicts by a specific field value, preserving order."""
    seen = set()
    result = []
    for record in records:
        val = record.get(key)
        if val not in seen:
            seen.add(val)
            result.append(record)
    return result


# ── SQLAlchemy ────────────────────────────────────────────────────────────────
def get_sqlite_engine(db_name: str = "scraping_lab.db") -> Engine:
    """Return a SQLAlchemy engine for a local SQLite database."""
    return create_engine(f"sqlite:///{db_name}", echo=False)


# ── MongoDB ───────────────────────────────────────────────────────────────────
def get_mongo_collection(
    db_name: str,
    collection_name: str,
    uri: str = "mongodb://localhost:27017",
) -> Collection:
    """Return a pymongo Collection handle."""
    client = MongoClient(uri)
    return client[db_name][collection_name]
