#!/usr/bin/env python3
"""
apt_search.py — Config-driven StreetEasy → Notion / Markdown apartment tracker.

Pure Python 3.9+ standard library (no pip install required).

Usage:
  python3 scripts/apt_search.py --dry-run --output-md output/listings.md
  python3 scripts/apt_search.py --config config.json --output-json output/listings.json
  python3 scripts/apt_search.py --full-sync
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import re
import sys
import time
from datetime import date, datetime
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

MOBILE_UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)


# ── Env & Config ───────────────────────────────────────────────────────────────

def load_dotenv(env_path: Path = Path(".env")) -> None:
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def load_config(path: Path) -> dict[str, Any]:
    if not path.exists():
        print(
            f"Config file '{path}' not found.\n"
            "Run `python3 scripts/setup_wizard.py` (or ask your AI agent to run QUESTIONNAIRE.md) first,\n"
            "or copy `config.example.json` to `config.json`.",
            file=sys.stderr,
        )
        sys.exit(1)
    return json.loads(path.read_text(encoding="utf-8"))


# ── Personalized Scoring Engine ────────────────────────────────────────────────

def price_ratio(price: int, max_price: int) -> float:
    """Return 0.4–1.0 based on how far below max_price the listing is."""
    if max_price <= 0:
        return 0.7
    ratio = price / max_price
    if ratio <= 0.72:
        return 1.0
    if ratio <= 0.82:
        return 0.88
    if ratio <= 0.90:
        return 0.72
    if ratio <= 0.95:
        return 0.56
    return 0.40


def light_ratio(unit: str) -> float:
    """Estimate natural light (0.25–1.0) from unit / floor hints."""
    if not unit:
        return 0.50
    u = unit.lower()
    if any(x in u for x in ("bsmt", "basement", "garden", "grd", "ground", "cellar")):
        return 0.25
    if "ph" in u or "penthouse" in u:
        return 1.0
    m = re.match(r"#?(\d+)", u)
    if m:
        floor = int(m.group(1))
        if floor >= 8:
            return 0.95
        if floor >= 5:
            return 0.85
        if floor >= 3:
            return 0.65
        if floor == 1:
            return 0.35
    return 0.50


def timing_ratio(available_at: str, target_move_in: str | None) -> float:
    """Score move-in date alignment (0.4–1.0)."""
    if not available_at:
        return 0.60
    try:
        avail = datetime.strptime(available_at[:10], "%Y-%m-%d").date()
        ref = (
            datetime.strptime(target_move_in[:10], "%Y-%m-%d").date()
            if target_move_in
            else date.today()
        )
        diff = abs((avail - ref).days)
        if diff <= 15:
            return 1.0
        if diff <= 30:
            return 0.80
        if diff <= 45:
            return 0.60
        return 0.40
    except ValueError:
        return 0.60


def noise_penalty(street: str, noisy_streets: list[str], max_penalty: int) -> int:
    s = (street or "").lower()
    for noisy in noisy_streets:
        if noisy.lower() in s:
            return int(round(max_penalty * 0.5))
    return 0


def calc_score(listing: dict[str, Any], config: dict[str, Any]) -> tuple[int, dict[str, float]]:
    """Calculate personalized Score /100 and per-factor breakdown."""
    weights = config.get("weights", {})
    nbhd = listing["neighborhood"]
    nbhd_scores = config.get("neighborhood_scores", {}).get(nbhd, {})
    max_price = config.get("search", {}).get("max_price", 4000)
    target_move_in = config.get("search", {}).get("target_move_in")
    noisy_streets = config.get("noisy_streets", [])

    effective_price = listing.get("net_price") or listing["price"]

    breakdown = {
        "commute": round(weights.get("commute", 30) * nbhd_scores.get("commute", 0.6), 1),
        "price_value": round(weights.get("price_value", 25) * price_ratio(effective_price, max_price), 1),
        "natural_light": round(weights.get("natural_light", 15) * light_ratio(listing.get("unit", "")), 1),
        "grocery": round(weights.get("grocery", 10) * nbhd_scores.get("grocery", 0.6), 1),
        "gym": round(weights.get("gym", 8) * nbhd_scores.get("gym", 0.6), 1),
        "parks": round(weights.get("parks", 6) * nbhd_scores.get("parks", 0.5), 1),
        "neighborhood_vibe": round(weights.get("neighborhood_vibe", 6) * nbhd_scores.get("vibe", 0.6), 1),
        "move_in_timing": round(weights.get("move_in_timing", 5) * timing_ratio(listing.get("available_at", ""), target_move_in), 1),
        "noise": float(noise_penalty(listing.get("street", ""), noisy_streets, weights.get("noise_max_penalty", -10))),
    }

    total = max(0, min(100, int(round(sum(breakdown.values())))))
    return total, breakdown


# ── StreetEasy Fetching & Parsing ──────────────────────────────────────────────

def bed_label(beds: int) -> str:
    if beds <= 0:
        return "Studio"
    if beds == 1:
        return "1 Bed"
    if beds == 2:
        return "2 Bed"
    return f"{beds} Bed"


def build_srp_url(slug: str, max_price: int, min_beds: int, max_beds: int, page: int = 1) -> str:
    beds_part = f"beds:{min_beds}" if min_beds == max_beds else f"beds:{min_beds}-{max_beds}"
    return f"https://streeteasy.com/for-rent/{slug}/price:-{max_price}|{beds_part}?sort_by=listed_desc&page={page}"


def extract_street_number(street: str) -> int | None:
    """Extract numbered Manhattan street (e.g. '100 East 75th Street' -> 75)."""
    m = re.search(r"\b(?:east|west|e\.?|w\.?)\s+(\d+)(?:st|nd|rd|th)?\b", street, re.IGNORECASE)
    if m:
        return int(m.group(1))
    m = re.search(r"\b(\d+)(?:st|nd|rd|th)\b", street, re.IGNORECASE)
    if m:
        return int(m.group(1))
    return None


def parse_rsc_listings(html: str, neighborhood: str, max_price: int, max_street: int | None = None) -> list[dict[str, Any]]:
    """Parse Next.js RSC payload embedded in StreetEasy SRP HTML."""
    listings: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    rsc_all = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', html, re.DOTALL)
    rsc_blob = "".join(rsc_all)
    if "urlPath" not in rsc_blob:
        return []

    node_chunks = re.split(r'\\"node\\":\{', rsc_blob)
    for chunk in node_chunks[1:]:
        url_m = re.search(r'urlPath\\":\\"(/[^\\\"]+)', chunk)
        price_m = re.search(r'\\"price\\":(\d+)', chunk)
        beds_m = re.search(r'bedroomCount\\":\s*(\d+)', chunk)
        unit_m = re.search(r'displayUnit\\":\\"([^\\\"]*)', chunk)
        street_m = re.search(r'\\"street\\":\\"([^\\\"]+)', chunk)
        avail_m = re.search(r'availableAt\\":\\"([^\\\"]+)', chunk)
        net_m = re.search(r'netEffectivePrice\\":(\d+)', chunk)
        sqft_m = re.search(r'livingAreaSize\\":(\d+)', chunk)
        saves_m = re.search(r'savedCount\\":(\d+)', chunk)
        photo_m = re.search(r'leadMedia.*?url\\":\\"(https://[^\\\"]+)', chunk)

        if not url_m or not price_m:
            continue

        full_url = f"https://streeteasy.com{url_m.group(1)}"
        if full_url in seen_urls:
            continue
        seen_urls.add(full_url)

        price = int(price_m.group(1))
        if price > max_price:
            continue

        street = street_m.group(1) if street_m else ""
        if max_street is not None:
            st_num = extract_street_number(street)
            if st_num is not None and st_num > max_street:
                continue

        beds = int(beds_m.group(1)) if beds_m else 0
        net = int(net_m.group(1)) if net_m else 0
        sqft = int(sqft_m.group(1)) if sqft_m and int(sqft_m.group(1)) > 0 else None

        listings.append({
            "url": full_url,
            "neighborhood": neighborhood,
            "street": street,
            "unit": unit_m.group(1) if unit_m else "",
            "beds": beds,
            "type": bed_label(beds),
            "price": price,
            "net_price": net if net > 0 else None,
            "sqft": sqft,
            "available_at": avail_m.group(1)[:10] if avail_m else "",
            "saves": int(saves_m.group(1)) if saves_m else 0,
            "photo_url": photo_m.group(1) if photo_m else "",
        })

    return listings


def parse_jsonld_listings(html: str, neighborhood: str, max_price: int, max_street: int | None = None) -> list[dict[str, Any]]:
    """Fallback parser using JSON-LD ApartmentComplex blocks on StreetEasy SRPs."""
    listings: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.DOTALL):
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        graph = data.get("@graph", [data]) if isinstance(data, dict) else data
        if not isinstance(graph, list):
            continue
        for item in graph:
            if not isinstance(item, dict) or item.get("@type") != "ApartmentComplex":
                continue
            url = item.get("url") or ""
            if not url or url in seen_urls:
                continue
            price_raw = str(item.get("additionalProperty", {}).get("value", ""))
            price_digits = re.sub(r"[^\d]", "", price_raw)
            if not price_digits:
                continue
            price = int(price_digits)
            if price > max_price:
                continue
            street = (item.get("address") or {}).get("streetAddress", "")
            if max_street is not None:
                st_num = extract_street_number(street)
                if st_num is not None and st_num > max_street:
                    continue
            seen_urls.add(url)
            photo = (item.get("photo") or {}).get("image", "")
            listings.append({
                "url": url,
                "neighborhood": neighborhood,
                "street": street,
                "unit": "",
                "beds": 0,
                "type": "Studio",
                "price": price,
                "net_price": None,
                "sqft": None,
                "available_at": "",
                "saves": 0,
                "photo_url": photo if isinstance(photo, str) else "",
            })
    return listings


def parse_listings(html: str, neighborhood: str, max_price: int, max_street: int | None = None) -> list[dict[str, Any]]:
    listings = parse_rsc_listings(html, neighborhood, max_price, max_street)
    if listings:
        return listings
    return parse_jsonld_listings(html, neighborhood, max_price, max_street)


def fetch_srp(
    slug: str,
    neighborhood: str,
    max_price: int,
    min_beds: int,
    max_beds: int,
    max_street: int | None = None,
    page: int = 1,
) -> list[dict[str, Any]]:
    url = build_srp_url(slug, max_price, min_beds, max_beds, page=page)
    req = Request(url, headers={
        "User-Agent": MOBILE_UA,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate",
    })
    try:
        with urlopen(req, timeout=15) as resp:
            raw = resp.read()
            if resp.info().get("Content-Encoding") == "gzip":
                raw = gzip.decompress(raw)
            html = raw.decode("utf-8", errors="replace")
    except Exception as e:
        print(f"  [warn] fetch error for {neighborhood}: {e}")
        return []

    if len(html) < 1000:
        print(f"  [warn] tiny response for {neighborhood} ({len(html)} bytes) — likely bot-blocked")
        return []

    return parse_listings(html, neighborhood, max_price, max_street)


# ── Notion Sync Helpers ────────────────────────────────────────────────────────

class NotionClient:
    def __init__(self, api_key: str, api_version: str = "2022-06-28"):
        self.api_key = api_key
        self.api_version = api_version

    def request(self, method: str, path: str, body: dict | None = None) -> dict[str, Any]:
        url = f"https://api.notion.com/v1{path}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = Request(url, data=data, method=method, headers={
            "Authorization": f"Bearer {self.api_key}",
            "Notion-Version": self.api_version,
            "Content-Type": "application/json",
        })
        try:
            with urlopen(req, timeout=15) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            print(f"  [warn] Notion {method} {path} error: {e}")
            return {}

    def get_all_listings(self, db_id: str) -> dict[str, dict[str, Any]]:
        listings: dict[str, dict[str, Any]] = {}
        cursor = None
        while True:
            body: dict[str, Any] = {"page_size": 100}
            if cursor:
                body["start_cursor"] = cursor
            resp = self.request("POST", f"/databases/{db_id}/query", body)
            for page in resp.get("results", []):
                props = page.get("properties", {})
                url_prop = props.get("Link", {}).get("url", "")
                status = (props.get("Status", {}).get("select") or {}).get("name", "")
                if url_prop:
                    listings[url_prop] = {"page_id": page["id"], "status": status}
            if not resp.get("has_more"):
                break
            cursor = resp.get("next_cursor")
        return listings

    def add_listing(self, db_id: str, listing: dict[str, Any], score: int, breakdown: dict[str, float]) -> None:
        title = f"{listing['street']} {listing['unit']}".strip()
        if title:
            title = f"{title}, {listing['neighborhood']}"
        else:
            title = listing["neighborhood"]

        summary = ", ".join(f"{k}:{v}" for k, v in breakdown.items() if v != 0)
        props: dict[str, Any] = {
            "Name": {"title": [{"text": {"content": title}}]},
            "Neighborhood": {"select": {"name": listing["neighborhood"]}},
            "Type": {"select": {"name": listing["type"]}},
            "Price": {"number": listing["price"]},
            "Link": {"url": listing["url"]},
            "Status": {"select": {"name": "To Investigate"}},
            "Score /100": {"number": score},
            "Notes": {"rich_text": [{"text": {"content": f"Auto-scored ({summary})"}}]},
        }
        if listing.get("net_price"):
            props["Net Rent"] = {"number": listing["net_price"]}
        if listing.get("sqft"):
            props["Sq Ft"] = {"number": listing["sqft"]}

        self.request("POST", "/pages", {
            "parent": {"database_id": db_id},
            "properties": props,
        })

    def delete_block(self, page_id: str) -> None:
        self.request("DELETE", f"/blocks/{page_id}")


# ── Local Exporters ────────────────────────────────────────────────────────────

def write_markdown_report(path: Path, scored: list[dict[str, Any]], config: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# {config.get('profile_name', 'NYC Apartment Search')} — {date.today()}",
        "",
        f"Found **{len(scored)}** matching listings (sorted by personalized Score /100).",
        "",
        "| Score | Address | Neighborhood | Type | Price | Net Rent | Available | Link |",
        "|---:|---|---|---|---:|---:|---|---|",
    ]
    for item in scored:
        addr = f"{item['street']} {item['unit']}".strip() or "—"
        net = f"${item['net_price']:,}" if item.get("net_price") else "—"
        avail = item.get("available_at") or "—"
        lines.append(
            f"| **{item['score']}** | {addr} | {item['neighborhood']} | {item['type']} "
            f"| ${item['price']:,} | {net} | {avail} | [StreetEasy]({item['url']}) |"
        )
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def write_json_report(path: Path, scored: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(scored, indent=2) + "\n", encoding="utf-8")


# ── Main ───────────────────────────────────────────────────────────────────────

def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="StreetEasy apartment crawler & personalized scorer")
    parser.add_argument("--config", default="config.json", help="Path to config.json")
    parser.add_argument("--dry-run", action="store_true", help="Do not write to Notion")
    parser.add_argument("--full-sync", action="store_true", help="Process all page listings")
    parser.add_argument("--output-md", default="", help="Write ranked listings to a Markdown file")
    parser.add_argument("--output-json", default="", help="Write ranked listings to a JSON file")
    args = parser.parse_args()

    config = load_config(Path(args.config))
    search_cfg = config["search"]
    notion_cfg = config.get("notion", {})
    use_notion = bool(notion_cfg.get("enabled")) and not args.dry_run

    notion_client: NotionClient | None = None
    existing: dict[str, dict[str, Any]] = {}

    if use_notion:
        api_key = os.environ.get("NOTION_API_KEY", "").strip()
        db_id = notion_cfg.get("listings_db_id", "").strip()
        if not api_key or not db_id:
            print("Notion is enabled in config.json, but NOTION_API_KEY or listings_db_id is missing.", file=sys.stderr)
            print("Run with `--dry-run --output-md output/listings.md` or run `scripts/init_notion.py` first.", file=sys.stderr)
            sys.exit(1)
        notion_client = NotionClient(api_key, notion_cfg.get("api_version", "2022-06-28"))
        print("Fetching existing Notion listings...")
        existing = notion_client.get_all_listings(db_id)
        print(f"  {len(existing)} listings already in Notion")

    print(f"\nNYC Apartment Search — {config.get('profile_name', 'Custom')} ({date.today()})")
    print(f"Budget <= ${search_cfg['max_price']:,} | Beds: {search_cfg['min_beds']}–{search_cfg['max_beds']}\n")

    all_scraped: dict[str, dict[str, Any]] = {}
    delay = float(search_cfg.get("request_delay_seconds", 1.5))
    pages = int(search_cfg.get("pages_per_neighborhood", 1))

    for n in search_cfg["neighborhoods"]:
        slug = n["slug"]
        name = n["name"]
        max_street = n.get("max_street")
        print(f"  Scraping {name}...", end=" ", flush=True)
        found_count = 0
        for p in range(1, pages + 1):
            batch = fetch_srp(
                slug=slug,
                neighborhood=name,
                max_price=search_cfg["max_price"],
                min_beds=search_cfg["min_beds"],
                max_beds=search_cfg["max_beds"],
                max_street=max_street,
                page=p,
            )
            found_count += len(batch)
            for item in batch:
                all_scraped[item["url"]] = item
            time.sleep(delay)
        print(f"{found_count} found")

    scored: list[dict[str, Any]] = []
    for item in all_scraped.values():
        score, breakdown = calc_score(item, config)
        enriched = dict(item)
        enriched["score"] = score
        enriched["score_breakdown"] = breakdown
        enriched["is_new"] = item["url"] not in existing
        scored.append(enriched)

    scored.sort(key=lambda x: (-x["score"], x["price"]))

    print(f"\nTop 10 Listings (out of {len(scored)} total):")
    for idx, item in enumerate(scored[:10], 1):
        net_str = f" (net ${item['net_price']:,})" if item.get("net_price") else ""
        addr = f"{item['street']} {item['unit']}".strip() or item["neighborhood"]
        print(f"  {idx:2}. [{item['score']:3}/100] {addr} — {item['type']} ${item['price']:,}{net_str} ({item['neighborhood']})")
        print(f"      {item['url']}")

    if args.output_md:
        write_markdown_report(Path(args.output_md), scored, config)
        print(f"\nWrote Markdown report -> {args.output_md}")

    if args.output_json:
        write_json_report(Path(args.output_json), scored)
        print(f"Wrote JSON report     -> {args.output_json}")

    if notion_client and use_notion:
        db_id = notion_cfg["listings_db_id"]
        new_items = [x for x in scored if x["is_new"]]
        removed = [
            (url, meta) for url, meta in existing.items()
            if url not in all_scraped and meta["status"] == "Pass"
        ]
        print(f"\nSyncing to Notion: +{len(new_items)} new, -{len(removed)} stale Pass")
        for item in new_items:
            notion_client.add_listing(db_id, item, item["score"], item["score_breakdown"])
            time.sleep(0.3)
        for _, meta in removed:
            notion_client.delete_block(meta["page_id"])
            time.sleep(0.3)
        print("Notion sync complete.")


if __name__ == "__main__":
    main()
