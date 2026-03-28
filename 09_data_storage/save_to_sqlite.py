"""
Data Storage: SQLite with SQLAlchemy ORM
Library: sqlalchemy
Best for: Structured relational data, deduplication, querying scraped data.
"""

import re
import requests
from bs4 import BeautifulSoup
from sqlalchemy import create_engine, String, Integer, Float, Boolean, select, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from rich import print
from rich.table import Table

HEADERS = {"User-Agent": "Mozilla/5.0 Chrome/124.0"}
DB_PATH = "scraping_lab.db"


# ── ORM Models ────────────────────────────────────────────────────────────────
class Base(DeclarativeBase):
    pass


class Book(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    price: Mapped[str] = mapped_column(String(20))
    price_float: Mapped[float | None] = mapped_column(Float)
    rating: Mapped[int] = mapped_column(Integer, default=0)
    in_stock: Mapped[bool] = mapped_column(Boolean, default=True)
    url: Mapped[str] = mapped_column(String(500), unique=True)

    def __repr__(self):
        return f"<Book {self.title[:30]!r} £{self.price_float}>"


# ── Database helpers ──────────────────────────────────────────────────────────
def get_engine():
    return create_engine(f"sqlite:///{DB_PATH}", echo=False)


def init_db(engine):
    Base.metadata.create_all(engine)
    print(f"[green]Database initialized: {DB_PATH}[/green]")


def upsert_books(engine, books: list[dict]):
    """Insert or update books — skip duplicates by URL."""
    with Session(engine) as session:
        inserted = 0
        for b in books:
            existing = session.execute(
                select(Book).where(Book.url == b["url"])
            ).scalar_one_or_none()

            if existing is None:
                session.add(Book(**b))
                inserted += 1
            else:
                for k, v in b.items():
                    setattr(existing, k, v)

        session.commit()
    print(f"[green]Upserted {len(books)} books ({inserted} new, {len(books)-inserted} updated)[/green]")


def bulk_insert(engine, books: list[dict]):
    """Bulk insert for large datasets — faster than individual inserts."""
    with Session(engine) as session:
        session.bulk_insert_mappings(Book, books)
        session.commit()
    print(f"[green]Bulk inserted {len(books)} books[/green]")


def query_stats(engine):
    """Run example queries."""
    with Session(engine) as session:
        total = session.execute(select(func.count()).select_from(Book)).scalar()
        avg_price = session.execute(select(func.avg(Book.price_float))).scalar()
        top_rated = session.execute(
            select(Book).where(Book.rating == 5).limit(3)
        ).scalars().all()

    table = Table(title="Database Query Results", show_lines=True)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Total books", str(total))
    table.add_row("Average price", f"£{avg_price:.2f}" if avg_price else "N/A")
    print(table)

    print("\n[bold]5-star books:[/bold]")
    for book in top_rated:
        print(f"  {book.title[:50]} — £{book.price_float}")


# ── Scrape + store ────────────────────────────────────────────────────────────
def scrape_and_store():
    resp = requests.get("https://books.toscrape.com", headers=HEADERS, timeout=15)
    soup = BeautifulSoup(resp.text, "lxml")
    rating_map = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

    books = []
    for a in soup.select("article.product_pod"):
        price_text = a.select_one("p.price_color").text.strip()
        try:
            price_float = float(re.sub(r"[^\d.]", "", price_text))
        except ValueError:
            price_float = None
        books.append({
            "title": a.h3.a["title"],
            "price": price_text,
            "price_float": price_float,
            "rating": rating_map.get(a.p["class"][1], 0),
            "in_stock": "In stock" in a.select_one("p.availability").text,
            "url": f"https://books.toscrape.com/{a.h3.a['href'].replace('../', '')}",
        })
    return books


def main():
    engine = get_engine()
    init_db(engine)

    books = scrape_and_store()
    print(f"Scraped {len(books)} books")

    upsert_books(engine, books)
    query_stats(engine)


if __name__ == "__main__":
    main()
