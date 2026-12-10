"""Hämtar aktiva annonser för alpin skid- och snowboardutrustning från Traderas officiella API (v4).

Användning:
    python scripts/fetch_tradera.py

Nycklarna läses från miljövariablerna TRADERA_APP_ID och TRADERA_APP_KEY,
eller från filen .env i projektets rot. Inga externa paket behövs.

Resultatet skrivs till site/data.json och läses av sajten.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from kategorier import SEKTIONER, kategorisera, kon

ROOT = Path(__file__).resolve().parent.parent
BASE = os.environ.get("TRADERA_BASE", "https://api.tradera.com/v4")
ROOT_CATEGORY = 343077          # "Alpint" på Tradera (skidkläder, slalom, hjälmar, snowboard ...)
ITEMS_PER_PAGE = 240            # max enligt Traderas dokumentation
MAX_PAGES = 40                  # säkerhetsgräns, långt under 10 000 anrop/dygn
PAUSE_SEK = 1.0                 # var snäll mot API:et


def load_env() -> None:
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"'))


def request(method: str, path: str, body: dict | None = None):
    headers = {
        "X-App-Id": os.environ["TRADERA_APP_ID"],
        "X-App-Key": os.environ["TRADERA_APP_KEY"],
        "Accept": "application/json",
    }
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2:      # för många anrop: vänta och försök igen
                time.sleep(30)
                continue
            sys.exit(f"Tradera svarade {e.code} på {path}: {e.read()[:300]!r}")
    return None


def flatten(category: dict, path: list[str], out: dict) -> None:
    name = category.get("name") or ""
    full = path + [name]
    out[category["id"]] = full
    for child in category.get("childCategories") or []:
        flatten(child, full, out)


def category_names() -> dict[int, list[str]]:
    """Returnerar {kategori-id: ["Alpint", "Slalom", "Skidor"]} för allt under ROOT_CATEGORY."""
    tree = request("GET", "/categories")
    roots = tree if isinstance(tree, list) else tree.get("categories") or tree.get("childCategories") or []

    def find(nodes):
        for n in nodes:
            if n.get("id") == ROOT_CATEGORY:
                return n
            hit = find(n.get("childCategories") or [])
            if hit:
                return hit
        return None

    node = find(roots)
    out: dict[int, list[str]] = {}
    if node:
        flatten(node, [], out)
    return out


LENGTH_RE = re.compile(r"(?<!\d)(\d{2,3})\]?\s?cm\b", re.I)
SIZE_RE = re.compile(r"\b(?:stl\.?|storlek|size|str\.?|mondo)\s*:?\s*(\d{2}(?:[.,]5)?)", re.I)


def parse_length(text: str) -> int | None:
    """Skid- eller brädlängd i cm, om den står i titeln (t.ex. "Atomic Redster 165 cm")."""
    for m in LENGTH_RE.finditer(text):
        cm = int(m.group(1))
        if 80 <= cm <= 200:
            return cm
    return None


MONDO_RE = re.compile(r"(\d{2}(?:[.,]5)?)\]?\s?mondo", re.I)


def parse_size(text: str) -> str | None:
    m = SIZE_RE.search(text) or MONDO_RE.search(text)
    return m.group(1).replace(",", ".") if m else None


def best_image(item: dict) -> str | None:
    links = item.get("imageLinks") or []
    for link in links:
        if isinstance(link, dict) and link.get("url"):
            return link["url"]
    return item.get("thumbnailLink")


def condition(item: dict) -> str | None:
    for attr in ((item.get("attributeValues") or {}).get("termAttributeValues") or []):
        if attr.get("name") == "condition" and attr.get("values"):
            return attr["values"][0]
    return None


def to_listing(item: dict, cats: dict[int, list[str]]) -> dict:
    title = (item.get("shortDescription") or "").strip()
    path = cats.get(item.get("categoryId"), [])
    price = item.get("buyItNowPrice") or item.get("maxBid") or item.get("nextBid")
    tradera_grupp = path[1] if len(path) > 1 else ""
    sektion, under = kategorisera(tradera_grupp, title)
    return {
        "id": item.get("id"),
        "title": title,
        "section": sektion,
        "sub": under,
        "gender": kon(title, sektion),
        "price": price,
        "buyNow": item.get("buyItNowPrice"),
        "bids": item.get("bidCount") or 0,
        "endDate": item.get("endDate"),
        "image": best_image(item),
        "url": (item.get("itemUrl") or "").replace("http://", "https://", 1),
        "condition": condition(item),
        "lengthCm": parse_length(title),
        "size": parse_size(title),
        "source": "Tradera",
    }


def fetch_all(cats: dict[int, list[str]]) -> list[dict]:
    listings, page = [], 1
    while page <= MAX_PAGES:
        result = request("POST", "/search/advanced", {
            "categoryId": ROOT_CATEGORY,
            "pageNumber": page,
            "itemsPerPage": ITEMS_PER_PAGE,
            "onlyItemsWithThumbnail": True,
        })
        items = (result or {}).get("items") or []
        listings += [to_listing(i, cats) for i in items if not i.get("isEnded")]
        total_pages = (result or {}).get("totalNumberOfPages") or 1
        print(f"Sida {page}/{total_pages}: {len(items)} annonser")
        if page >= total_pages or not items:
            break
        page += 1
        time.sleep(PAUSE_SEK)
    return listings


def main() -> None:
    load_env()
    if not os.environ.get("TRADERA_APP_ID") or not os.environ.get("TRADERA_APP_KEY"):
        sys.exit("Saknar TRADERA_APP_ID och TRADERA_APP_KEY. Se README.md.")
    cats = category_names()
    listings = fetch_all(cats)
    out = {
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "count": len(listings),
        "sections": [{"id": i, "name": n} for i, n in SEKTIONER],
        "listings": listings,
    }
    (ROOT / "site" / "data.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(f"Klart: {len(listings)} annonser sparade i site/data.json")


if __name__ == "__main__":
    main()
