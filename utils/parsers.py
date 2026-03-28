"""
Reusable HTML/text parsing helpers used across all scraping modules.
"""

import re
import json
from dateutil import parser as dateparser


def extract_json_from_script(html: str, var_name: str) -> dict | list | None:
    """
    Extract a JavaScript variable embedded in a <script> tag.

    Example:
        window.__INITIAL_STATE__ = {"user": ...};
        extract_json_from_script(html, "window.__INITIAL_STATE__")
    """
    pattern = re.escape(var_name) + r"\s*=\s*(\{.*?\}|\[.*?\])\s*;"
    match = re.search(pattern, html, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            return None
    return None


def clean_price(price_str: str) -> float | None:
    """
    Normalize a price string to a float.
    '$1,234.56'  -> 1234.56
    '£9.99'      -> 9.99
    '1 234,56'   -> 1234.56  (European format)
    """
    if not price_str:
        return None
    cleaned = re.sub(r"[^\d.,]", "", price_str.strip())
    # European format: 1.234,56
    if re.match(r"^\d{1,3}(\.\d{3})*(,\d+)?$", cleaned):
        cleaned = cleaned.replace(".", "").replace(",", ".")
    else:
        cleaned = cleaned.replace(",", "")
    try:
        return float(cleaned)
    except ValueError:
        return None


def normalize_date(date_str: str) -> str | None:
    """
    Parse a date string in any common format and return ISO 8601 (YYYY-MM-DD).
    """
    if not date_str:
        return None
    try:
        return dateparser.parse(date_str, fuzzy=True).strftime("%Y-%m-%d")
    except (ValueError, OverflowError):
        return None


def extract_emails(text: str) -> list[str]:
    """Extract all email addresses from a block of text."""
    return re.findall(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", text)


def extract_phone_numbers(text: str) -> list[str]:
    """Extract common phone number patterns (US, international)."""
    pattern = r"""
        (?:\+?\d{1,3}[\s\-.])?       # country code
        \(?\d{2,4}\)?                 # area code
        [\s\-.]?\d{3,4}              # first part
        [\s\-.]?\d{3,4}              # second part
    """
    return re.findall(pattern, text, re.VERBOSE)


def safe_get(d: dict, *keys, default=None):
    """
    Safely traverse nested dicts/lists without KeyError/IndexError.

    safe_get(data, "user", "address", "city", default="unknown")
    """
    for key in keys:
        if isinstance(d, dict):
            d = d.get(key, default)
        elif isinstance(d, list) and isinstance(key, int):
            try:
                d = d[key]
            except IndexError:
                return default
        else:
            return default
    return d
