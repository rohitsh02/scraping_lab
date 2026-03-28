"""
End-to-End Scraping Pipeline
Ties together: async fetch → BS4 parse → pydantic validate → deduplicate → SQLite + JSONL

Libraries: httpx, beautifulsoup4, pydantic, sqlalchemy, loguru, rich
"""

import asyncio
import re
import sys
from pathlib import Path

import httpx
from bs4 import BeautifulSoup
from pydantic import BaseModel, field_validator, HttpUrl
from sqlalchemy import create_engine, String, Integer, Float, Boolean, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from loguru import logger
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn
from rich import print

# ── Logging ───────────────────────────────────────────────────────────────────
logger.remove()
logger.add(sys.stderr, level="INFO", format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | {message}")
logger.add("pipeline.log", level="DEBUG", rotation="10 MB")

URLS = [f"https://books.toscrape.com/catalogue/page-{i}.html" for i in range(1, 6)]
CONCURRENCY = 5
HEADERS = {"User-Agent": "Mozilla/5.0 Chrome/124.0"}


# ── Pydantic model ────────────────────────────────────────────────────────────
class BookRecord(BaseModel):
    title: str
    price: str
    price_float: float
    rating: int
    in_stock: bool
    url: str

    @field_validator("title")
    @classmethod
    def strip_title(cls, v: str) -> str:
        return v.strip()

    @field_validator("price_float")
    @classmethod
    def positive_price(cls, v: float) -> float:
        if v < 0:
            raise ValueError("Price must be positive")
        return round(v, 2)

    @field_validator("rating")
    @classmethod
    def valid_rating(cls, v: int) -> int:
        if not 0 <= v <= 5:
            raise ValueError("Rating must be 0–5")
        return v


# ── SQLAlchemy model ──────────────────────────────────────────────────────────
class Base(DeclarativeBase):
    pass


class BookRow(Base):
    __tablename__ = "pipeline_books"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(500))
    price: Mapped[str] = mapped_column(String(20))
    price_float: Mapped[float] = mapped_column(Float)
    rating: Mapped[int] = mapped_column(Integer)
    in_stock: Mapped[bool] = mapped_column(Boolean)
    url: Mapped[str] = mapped_column(String(500), unique=True)


# ── Fetch ─────────────────────────────────────────────────────────────────────
async def fetch_page(url: str, client: httpx.AsyncClient, sem: asyncio.Semaphore) -> str:
    async with sem:
        logger.debug(f"Fetching {url}")
        resp = await client.get(url, headers=HEADERS)
        resp.raise_for_status()
        return resp.text


# ── Parse ─────────────────────────────────────────────────────────────────────
RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

def parse_page(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    books = []
    for article in soup.select("article.product_pod"):
        price_text = article.select_one("p.price_color").text.strip()
        try:
            price_float = float(re.sub(r"[^\d.]", "", price_text))
        except ValueError:
            continue
        href = article.h3.a["href"].replace("../", "")
        books.append({
            "title": article.h3.a["title"],
            "price": price_text,
            "price_float": price_float,
            "rating": RATING_MAP.get(article.p["class"][1], 0),
            "in_stock": "In stock" in article.select_one("p.availability").text,
            "url": f"https://books.toscrape.com/catalogue/{href}",
        })
    return books


# ── Validate ──────────────────────────────────────────────────────────────────
def validate(raw: list[dict]) -> list[BookRecord]:
    valid, invalid = [], 0
    for item in raw:
        try:
            valid.append(BookRecord(**item))
        except Exception as e:
            logger.warning(f"Validation failed: {e}")
            invalid += 1
    logger.info(f"Validation: {len(valid)} valid, {invalid} invalid")
    return valid


# ── Deduplicate ───────────────────────────────────────────────────────────────
def deduplicate(records: list[BookRecord]) -> list[BookRecord]:
    seen = set()
    result = []
    for r in records:
        if r.url not in seen:
            seen.add(r.url)
            result.append(r)
    logger.info(f"Deduplication: {len(records)} → {len(result)} records")
    return result


# ── Store: SQLite ─────────────────────────────────────────────────────────────
def store_sqlite(records: list[BookRecord], db_path: str = "pipeline_output.db"):
    engine = create_engine(f"sqlite:///{db_path}", echo=False)
    Base.metadata.create_all(engine)
    inserted = 0
    with Session(engine) as session:
        for r in records:
            exists = session.execute(select(BookRow).where(BookRow.url == r.url)).scalar_one_or_none()
            if not exists:
                session.add(BookRow(**r.model_dump()))
                inserted += 1
        session.commit()
    logger.info(f"SQLite: {inserted} new rows inserted → {db_path}")


# ── Store: JSONL ──────────────────────────────────────────────────────────────
def store_jsonl(records: list[BookRecord], path: str = "pipeline_output.jsonl"):
    import json
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(r.model_dump_json() + "\n")
    logger.info(f"JSONL: {len(records)} records → {path}")


# ── Main pipeline ─────────────────────────────────────────────────────────────
async def run_pipeline():
    sem = asyncio.Semaphore(CONCURRENCY)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("{task.completed}/{task.total}"),
        TimeElapsedColumn(),
    ) as progress:

        fetch_task = progress.add_task("[cyan]Fetching pages...", total=len(URLS))

        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
            async def fetch_and_advance(url):
                result = await fetch_page(url, client, sem)
                progress.advance(fetch_task)
                return result

            pages = await asyncio.gather(
                *[fetch_and_advance(u) for u in URLS],
                return_exceptions=True,
            )

    # Parse
    raw = []
    for page in pages:
        if isinstance(page, Exception):
            logger.error(f"Fetch error: {page}")
        else:
            raw.extend(parse_page(page))
    logger.info(f"Parsed {len(raw)} raw records")

    # Validate + deduplicate
    records = deduplicate(validate(raw))

    # Store
    store_sqlite(records)
    store_jsonl(records)

    print(f"\n[bold green]Pipeline complete: {len(records)} books stored[/bold green]")
    print(f"  → pipeline_output.db")
    print(f"  → pipeline_output.jsonl")
    print(f"  → pipeline.log")


if __name__ == "__main__":
    asyncio.run(run_pipeline())
