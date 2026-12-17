#!/usr/bin/env python3
"""
init_notion.py — Bootstrap the Notion databases for nyc-apt-agent.

Given a parent Notion page ID (shared with your Notion integration) and
NOTION_API_KEY in the environment (or .env), creates:
  1. "NYC Apartment Listings" database
  2. "Top 3 Picks" database
And updates `config.json` with their database IDs.

Usage:
  export NOTION_API_KEY="secret_..."
  python3 scripts/init_notion.py --parent-page-id <NOTION_PAGE_ID>
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

NOTION_VERSION = "2022-06-28"


def load_dotenv(env_path: Path = Path(".env")) -> None:
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def notion_post(api_key: str, path: str, body: dict) -> dict:
    req = Request(
        f"https://api.notion.com/v1{path}",
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Notion-Version": NOTION_VERSION,
            "Content-Type": "application/json",
        },
    )
    try:
        with urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")
        print(f"Notion API error ({e.code}): {detail}", file=sys.stderr)
        sys.exit(1)


def create_listings_db(api_key: str, parent_page_id: str) -> str:
    payload = {
        "parent": {"type": "page_id", "page_id": parent_page_id},
        "title": [{"type": "text", "text": {"content": "NYC Apartment Listings"}}],
        "properties": {
            "Name": {"title": {}},
            "Neighborhood": {"select": {}},
            "Type": {"select": {"options": [
                {"name": "Studio", "color": "blue"},
                {"name": "1 Bed", "color": "green"},
                {"name": "2 Bed", "color": "purple"},
                {"name": "3+ Bed", "color": "orange"},
            ]}},
            "Price": {"number": {"format": "dollar"}},
            "Net Rent": {"number": {"format": "dollar"}},
            "Sq Ft": {"number": {"format": "number"}},
            "Score /100": {"number": {"format": "number"}},
            "Commute Score": {"select": {"options": [
                {"name": "Excellent", "color": "yellow"},
                {"name": "Good", "color": "green"},
                {"name": "Fair", "color": "gray"},
            ]}},
            "Grocery Proximity": {"select": {"options": [
                {"name": "Very Close", "color": "green"},
                {"name": "Close 5-10 min", "color": "blue"},
                {"name": "Farther", "color": "purple"},
            ]}},
            "Gym Proximity": {"select": {"options": [
                {"name": "Very Close", "color": "green"},
                {"name": "Close 5-10 min", "color": "pink"},
                {"name": "Farther", "color": "purple"},
            ]}},
            "Park/Waterfront": {"select": {}},
            "Natural Light": {"select": {"options": [
                {"name": "Likely Good (high floor / corner)", "color": "green"},
                {"name": "Unknown", "color": "gray"},
                {"name": "Likely Dark (low floor / basement)", "color": "red"},
            ]}},
            "Noise Level": {"select": {}},
            "Noise Penalty": {"number": {"format": "number"}},
            "Value": {"select": {"options": [
                {"name": "Excellent", "color": "green"},
                {"name": "Good", "color": "blue"},
                {"name": "Fair", "color": "gray"},
            ]}},
            "Kitchen": {"select": {}},
            "Aesthetics": {"select": {}},
            "Data Quality": {"number": {"format": "number"}},
            "Status": {"select": {"options": [
                {"name": "To Investigate", "color": "yellow"},
                {"name": "Would tour", "color": "blue"},
                {"name": "Interested", "color": "green"},
                {"name": "Loved", "color": "pink"},
                {"name": "Pass", "color": "gray"},
            ]}},
            "Link": {"url": {}},
            "Why": {"rich_text": {}},
            "Notes": {"rich_text": {}},
            "QA Notes": {"rich_text": {}},
        },
    }
    res = notion_post(api_key, "/databases", payload)
    return res["id"]


def create_top_picks_db(api_key: str, parent_page_id: str) -> str:
    payload = {
        "parent": {"type": "page_id", "page_id": parent_page_id},
        "title": [{"type": "text", "text": {"content": "Top 3 Picks"}}],
        "properties": {
            "Name": {"title": {}},
            "Rank": {"select": {"options": [
                {"name": "#1", "color": "yellow"},
                {"name": "#2", "color": "gray"},
                {"name": "#3", "color": "brown"},
            ]}},
            "Score /100": {"number": {"format": "number"}},
            "Price": {"number": {"format": "dollar"}},
            "Neighborhood": {"select": {}},
            "Link": {"url": {}},
            "Why Top 3": {"rich_text": {}},
        },
    }
    res = notion_post(api_key, "/databases", payload)
    return res["id"]


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Create Notion databases for nyc-apt-agent")
    parser.add_argument("--parent-page-id", required=True, help="Notion page ID shared with your integration")
    parser.add_argument("--config", default="config.json", help="Config file to update (default: config.json)")
    args = parser.parse_args()

    api_key = os.environ.get("NOTION_API_KEY", "").strip()
    if not api_key:
        print("Error: NOTION_API_KEY is not set. Add it to .env or export it first.", file=sys.stderr)
        sys.exit(1)

    print("Creating 'NYC Apartment Listings' database...")
    listings_db_id = create_listings_db(api_key, args.parent_page_id)
    print(f"  Created: {listings_db_id}")

    print("Creating 'Top 3 Picks' database...")
    top_picks_db_id = create_top_picks_db(api_key, args.parent_page_id)
    print(f"  Created: {top_picks_db_id}")

    cfg_path = Path(args.config)
    if cfg_path.exists():
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg.setdefault("notion", {})
        cfg["notion"]["enabled"] = True
        cfg["notion"]["parent_page_id"] = args.parent_page_id
        cfg["notion"]["listings_db_id"] = listings_db_id
        cfg["notion"]["top_picks_db_id"] = top_picks_db_id
        cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
        print(f"Updated {cfg_path} with Notion database IDs.")
    else:
        print(f"Note: {cfg_path} not found yet. Save these IDs when you run setup_wizard.py.")


if __name__ == "__main__":
    main()
