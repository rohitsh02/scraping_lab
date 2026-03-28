"""
Data Storage: MongoDB with pymongo
Library: pymongo
Best for: Flexible document storage — scraped data with varying fields,
          nested structures (JSON-like), large collections.

Prerequisites: MongoDB running locally (brew services start mongodb-community)
               or use MongoDB Atlas (free tier).
"""

import re
import requests
from bs4 import BeautifulSoup
from pymongo import MongoClient, ASCENDING
from pymongo.errors import BulkWriteError
from rich import print
from rich.table import Table

HEADERS = {"User-Agent": "Mozilla/5.0 Chrome/124.0"}
MONGO_URI = "mongodb://localhost:27017"
DB_NAME = "scraping_lab"
COLLECTION_NAME = "books"


def get_collection():
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
    # Test connection
    client.server_info()
    return client[DB_NAME][COLLECTION_NAME]


def setup_indexes(collection):
    """Create indexes for fast deduplication and queries."""
    collection.create_index([("url", ASCENDING)], unique=True)
    collection.create_index([("rating", ASCENDING)])
    collection.create_index([("price_float", ASCENDING)])
    print("[green]Indexes created[/green]")


def upsert_books(collection, books: list[dict]):
    """Upsert each book — update if URL exists, insert if new."""
    inserted = updated = 0
    for book in books:
        result = collection.update_one(
            {"url": book["url"]},          # filter
            {"$set": book},                # update
            upsert=True,                   # insert if not found
        )
        if result.upserted_id:
            inserted += 1
        else:
            updated += 1
    print(f"[green]MongoDB upsert: {inserted} inserted, {updated} updated[/green]")


def bulk_insert_ordered(collection, books: list[dict]):
    """
    Bulk insert — fastest for initial loads.
    ordered=False continues on duplicate key errors instead of stopping.
    """
    try:
        result = collection.insert_many(books, ordered=False)
        print(f"[green]Bulk insert: {len(result.inserted_ids)} documents[/green]")
    except BulkWriteError as e:
        inserted = e.details.get("nInserted", 0)
        errors = len(e.details.get("writeErrors", []))
        print(f"[yellow]Bulk insert: {inserted} inserted, {errors} skipped (duplicates)[/yellow]")


def query_examples(collection):
    """Demonstrate common MongoDB query patterns."""
    table = Table(title="MongoDB Query Results", show_lines=True)
    table.add_column("Query", style="cyan")
    table.add_column("Result", style="green")

    # Count
    total = collection.count_documents({})
    table.add_row("Total documents", str(total))

    # Filter by rating
    five_star = collection.count_documents({"rating": 5})
    table.add_row("5-star books", str(five_star))

    # Aggregation: average price
    pipeline = [{"$group": {"_id": None, "avg_price": {"$avg": "$price_float"}}}]
    agg = list(collection.aggregate(pipeline))
    avg = agg[0]["avg_price"] if agg else 0
    table.add_row("Average price", f"£{avg:.2f}")

    print(table)

    # Find with projection (only return title and price, not _id)
    print("\n[bold]Sample books (projection):[/bold]")
    for doc in collection.find(
        {"rating": {"$gte": 4}},
        {"_id": 0, "title": 1, "price_float": 1, "rating": 1}
    ).sort("price_float", ASCENDING).limit(3):
        print(f"  ★{doc['rating']} | £{doc['price_float']:.2f} | {doc['title'][:50]}")


def scrape_books() -> list[dict]:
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
            "url": f"https://books.toscrape.com/{a.h3.a['href'].replace('../', '')}",
        })
    return books


def main():
    try:
        collection = get_collection()
        print("[green]MongoDB connected[/green]")
    except Exception as e:
        print(f"[red]MongoDB connection failed: {e}[/red]")
        print("[yellow]Start MongoDB: brew services start mongodb-community[/yellow]")
        print("[yellow]Or use MongoDB Atlas: update MONGO_URI with your connection string[/yellow]")
        return

    setup_indexes(collection)

    books = scrape_books()
    print(f"Scraped {len(books)} books")

    upsert_books(collection, books)
    query_examples(collection)


if __name__ == "__main__":
    main()
