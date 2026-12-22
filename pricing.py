"""The small business service behind the lab. It has no web dependencies."""

import json
from pathlib import Path
from urllib.parse import parse_qs


CONFIG = Path(__file__).parent / "config"


def read_price():
    # The drill takes priority, but never changes the original price file.
    file = CONFIG / "drill.json"
    if not file.exists():
        file = CONFIG / "price.json"

    try:
        data = json.loads(file.read_text(encoding="utf-8-sig"))
        price = data["price_inr"]
    except (OSError, ValueError, KeyError, TypeError):
        return None

    # Reject strings, decimals, booleans and out-of-range prices.
    if type(price) is int and 1 <= price <= 999:
        return price
    return None


def quote(query, price):
    """Return the HTTP status and JSON data for one quote."""
    values = parse_qs(query, keep_blank_values=True).get("cups", [])
    if len(values) != 1 or values[0] not in {"1", "2", "3", "4", "5"}:
        return 400, {"error": "Use one cups value from 1 to 5"}
    if price is None:
        return 503, {"error": "Invalid price config"}

    cups = int(values[0])
    return 200, {"cups": cups, "total_inr": cups * price}
