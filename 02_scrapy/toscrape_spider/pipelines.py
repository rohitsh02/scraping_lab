"""
Scrapy Pipelines — process, clean, and store items after extraction.

Pipeline order (defined in settings.py):
  100 → DuplicateFilterPipeline  (drop duplicate URLs)
  200 → CleanTextPipeline        (normalize whitespace, price)
  800 → JsonWriterPipeline       (write JSONL output file)
"""

import json
import re
import unicodedata
from pathlib import Path


class DuplicateFilterPipeline:
    """Drop items whose URL has already been seen in this crawl."""

    def open_spider(self, spider):
        self.seen_urls: set[str] = set()

    def process_item(self, item, spider):
        url = item.get("url")
        if url in self.seen_urls:
            from scrapy.exceptions import DropItem
            raise DropItem(f"Duplicate URL: {url}")
        self.seen_urls.add(url)
        return item


class CleanTextPipeline:
    """Normalize text fields and convert price string to float."""

    @staticmethod
    def clean(text: str) -> str:
        if not text:
            return ""
        # Normalize unicode (e.g. smart quotes → ASCII)
        text = unicodedata.normalize("NFKD", text)
        # Collapse whitespace
        return " ".join(text.split())

    def process_item(self, item, spider):
        if "title" in item:
            item["title"] = self.clean(item["title"])
        if "text" in item:
            item["text"] = self.clean(item["text"])
        if "author" in item:
            item["author"] = self.clean(item["author"])

        # Convert "£12.99" → 12.99
        if "price" in item and item["price"]:
            match = re.search(r"[\d.]+", item["price"])
            item["price_float"] = float(match.group()) if match else None

        return item


class JsonWriterPipeline:
    """Write all items to a JSONL file (one JSON object per line)."""

    def open_spider(self, spider):
        output_path = Path(f"{spider.name}_output.jsonl")
        self.file = open(output_path, "w", encoding="utf-8")
        spider.logger.info(f"JsonWriterPipeline: writing to {output_path}")

    def close_spider(self, spider):
        self.file.close()

    def process_item(self, item, spider):
        line = json.dumps(dict(item), ensure_ascii=False)
        self.file.write(line + "\n")
        return item
