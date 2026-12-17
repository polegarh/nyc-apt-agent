#!/usr/bin/env python3
"""
setup_wizard.py — Friendly interactive questionnaire for NYC Apartment Agent.

Asks about your neighborhoods, budget, places you care about (work, grocery,
gym, parks), and priority rankings, then generates a personalized `config.json`
and `SCORING_RUBRIC.md`.

Zero third-party dependencies (Python 3.9+ stdlib only).
Usage: python3 scripts/setup_wizard.py [--output config.json]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

NEIGHBORHOOD_CATALOG = [
    ("west-village", "West Village"),
    ("greenwich-village", "Greenwich Village"),
    ("east-village", "East Village"),
    ("chelsea", "Chelsea"),
    ("flatiron", "Flatiron"),
    ("soho", "SoHo"),
    ("tribeca", "Tribeca"),
    ("lower-east-side", "Lower East Side"),
    ("gramercy-park", "Gramercy Park"),
    ("murray-hill", "Murray Hill"),
    ("hells-kitchen", "Hell's Kitchen"),
    ("upper-east-side", "Upper East Side"),
    ("upper-west-side", "Upper West Side"),
    ("williamsburg", "Williamsburg"),
    ("greenpoint", "Greenpoint"),
    ("brooklyn-heights", "Brooklyn Heights"),
    ("cobble-hill", "Cobble Hill"),
    ("park-slope", "Park Slope"),
    ("long-island-city", "Long Island City"),
    ("astoria", "Astoria"),
]

DEFAULT_NOISY_STREETS = [
    "avenue a", "avenue b", "avenue c", "avenue d",
    "broadway", "houston", "delancey", "canal",
    "14th", "23rd", "34th", "42nd",
]


def prompt_str(question: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    val = input(f"{question}{suffix}: ").strip()
    return val if val else default


def prompt_int(question: str, default: int, min_val: int = 0, max_val: int = 100000) -> int:
    while True:
        raw = prompt_str(question, str(default))
        try:
            n = int(raw.replace(",", "").replace("$", ""))
            if min_val <= n <= max_val:
                return n
        except ValueError:
            pass
        print(f"  Please enter a number between {min_val} and {max_val}.")


def prompt_yes_no(question: str, default: bool = False) -> bool:
    hint = "Y/n" if default else "y/N"
    raw = input(f"{question} [{hint}]: ").strip().lower()
    if not raw:
        return default
    return raw in ("y", "yes")


def normalize_weights(ratings: dict[str, int]) -> dict[str, int]:
    """Convert 1-5 priority ratings into integer weights summing to 100."""
    total = sum(max(0, v) for v in ratings.values())
    if total == 0:
        equal = 100 // len(ratings)
        weights = {k: equal for k in ratings}
        first_key = next(iter(weights))
        weights[first_key] += 100 - sum(weights.values())
        return weights

    raw = {k: (100.0 * max(0, v) / total) for k, v in ratings.items()}
    floored = {k: int(v) for k, v in raw.items()}
    remainder = 100 - sum(floored.values())
    # Distribute rounding remainder to keys with largest fractional parts
    by_frac = sorted(raw.keys(), key=lambda k: raw[k] - floored[k], reverse=True)
    for k in by_frac[:remainder]:
        floored[k] += 1
    return floored


def render_rubric_md(config: dict) -> str:
    s = config["search"]
    w = config["weights"]
    a = config["anchors"]
    nbhds = ", ".join(
        f"{n['name']} (max {n['max_street']}th St)" if n.get("max_street") else n["name"]
        for n in s["neighborhoods"]
    )
    bed_label = f"{s['min_beds']}–{s['max_beds']} BR (0 = Studio)"
    lines = [
        f"# Personalized Apartment Scoring Rubric — {config['profile_name']}",
        "",
        "## Search Criteria",
        f"- **Neighborhoods:** {nbhds}",
        f"- **Bedrooms:** {bed_label}",
        f"- **Max Monthly Budget:** ${s['max_price']:,}/mo",
        f"- **Target Move-In:** {s.get('target_move_in') or 'Flexible'}",
        "",
        "## Proximity Anchors",
        f"- **Work / Commute:** {a['work']['address'] or 'Remote / N/A'}",
        f"- **Grocery:** {a['grocery']['label']} ({', '.join(a['grocery']['locations']) or 'Any nearby'})",
        f"- **Gym / Fitness:** {a['gym']['label']} ({', '.join(a['gym']['locations']) or 'Any nearby'})",
        f"- **Parks / Waterfront:** {', '.join(a['parks']['locations']) or 'Any nearby'}",
    ]
    if a.get("custom"):
        for item in a["custom"]:
            lines.append(f"- **Custom Anchor:** {item}")

    lines += [
        "",
        "## Personalized Score /100 Weights",
        "",
        "| Factor | Max Points |",
        "|---|---|",
        f"| Commute | {w['commute']} |",
        f"| Price / Value | {w['price_value']} |",
        f"| Natural Light & Floor | {w['natural_light']} |",
        f"| Grocery Proximity | {w['grocery']} |",
        f"| Gym Proximity | {w['gym']} |",
        f"| Parks & Waterfront | {w['parks']} |",
        f"| Neighborhood Preference | {w['neighborhood_vibe']} |",
        f"| Move-In Timing | {w['move_in_timing']} |",
        f"| Noise Penalty (busy street) | up to {w['noise_max_penalty']} |",
        "",
        "## Photo / Visual Analysis Criteria (for Vision AI / QA)",
    ]
    for crit in config.get("photo_analysis", {}).get("criteria", []):
        lines.append(f"- {crit}")
    lines.append("")
    return "\n".join(lines)


def run_wizard(output_path: Path) -> None:
    print("\n" + "=" * 64)
    print("  NYC Apartment Agent — Friendly Setup Questionnaire")
    print("=" * 64)
    print("Answer a few quick questions to build your custom scoring rubric.\n")

    profile_name = prompt_str("What should we call this search?", "My NYC Apartment Search")

    # 1. Neighborhoods
    print("\n--- Step 1: Neighborhoods ---")
    for idx, (_, name) in enumerate(NEIGHBORHOOD_CATALOG, 1):
        print(f"  {idx:2}. {name}")
    print("Enter numbers separated by commas (e.g. 1,3,4,14), or type custom StreetEasy slugs.")
    raw_nbhd = prompt_str("Your neighborhoods", "1,3,4,14")

    chosen_neighborhoods = []
    seen_slugs = set()
    for token in raw_nbhd.split(","):
        token = token.strip()
        if not token:
            continue
        if token.isdigit():
            i = int(token) - 1
            if 0 <= i < len(NEIGHBORHOOD_CATALOG):
                slug, name = NEIGHBORHOOD_CATALOG[i]
            else:
                continue
        else:
            slug = token.lower().replace(" ", "-")
            name = token.replace("-", " ").title()
        if slug in seen_slugs:
            continue
        seen_slugs.add(slug)
        max_street = None
        if slug in ("upper-east-side", "upper-west-side"):
            cap = prompt_str(f"  Optional max street number for {name} (blank for no cap)", "86")
            if cap.isdigit():
                max_street = int(cap)
        chosen_neighborhoods.append({"slug": slug, "name": name, "max_street": max_street})

    if not chosen_neighborhoods:
        chosen_neighborhoods = [{"slug": "west-village", "name": "West Village", "max_street": None}]

    # 2. Budget & size
    print("\n--- Step 2: Size, Budget & Move-In ---")
    min_beds = prompt_int("Minimum bedrooms (0 = Studio, 1 = 1BR, 2 = 2BR)", 0, 0, 5)
    max_beds = prompt_int("Maximum bedrooms", max(1, min_beds), min_beds, 6)
    max_price = prompt_int("Max monthly rent ($)", 3800, 1000, 50000)
    target_move_in = prompt_str("Target move-in date (YYYY-MM-DD, or leave blank if flexible)", "") or None

    # 3. Proximity anchors
    print("\n--- Step 3: Places You Care About (Proximity Anchors) ---")
    work_addr = prompt_str("Work / office / school address or area (or 'Remote')", "Midtown Manhattan")
    grocery_label = prompt_str("Favorite grocery store(s)", "Trader Joe's / Whole Foods")
    gym_label = prompt_str("Gym / fitness studio(s)", "Equinox / Life Time")
    parks_pref = prompt_str("Favorite parks or waterfronts (comma-separated)", "Hudson River Park, Central Park")
    custom_anchor = prompt_str("Any other place you care about? (optional)", "")

    # 4. Priority ranking
    print("\n--- Step 4: Rank What Matters Most (1 = don't care, 5 = top priority) ---")
    ratings = {
        "commute": prompt_int("  Commute to work/school (1-5)", 5, 1, 5),
        "price_value": prompt_int("  Price / value for money (1-5)", 5, 1, 5),
        "natural_light": prompt_int("  Natural light & high floor (1-5)", 4, 1, 5),
        "grocery": prompt_int(f"  Proximity to {grocery_label} (1-5)", 3, 1, 5),
        "gym": prompt_int(f"  Proximity to {gym_label} (1-5)", 3, 1, 5),
        "parks": prompt_int("  Parks & waterfront access (1-5)", 2, 1, 5),
        "neighborhood_vibe": prompt_int("  Neighborhood vibe / preference (1-5)", 4, 1, 5),
        "move_in_timing": prompt_int("  Move-in timing match (1-5)", 2, 1, 5),
    }
    noise_importance = prompt_int("  Quiet street / avoiding loud avenues (1-5)", 4, 1, 5)
    weights = normalize_weights(ratings)
    weights["noise_max_penalty"] = -int(round(noise_importance * 2))

    # 5. Per-neighborhood quick preference & proximity ratings
    print("\n--- Step 5: Rate Your Chosen Neighborhoods (1-5, or press Enter for defaults) ---")
    print("Tip: If you use Claude Code / Codex / OpenClaw, it can auto-fill exact NYC transit scores for you!")
    neighborhood_scores = {}
    for n in chosen_neighborhoods:
        name = n["name"]
        print(f"\n  {name}:")
        c = prompt_int("    Commute convenience (1-5)", 4, 1, 5) / 5.0
        g = prompt_int(f"    Grocery ({grocery_label}) proximity (1-5)", 4, 1, 5) / 5.0
        gym = prompt_int(f"    Gym ({gym_label}) proximity (1-5)", 3, 1, 5) / 5.0
        p = prompt_int("    Parks / waterfront proximity (1-5)", 4, 1, 5) / 5.0
        v = prompt_int("    Overall neighborhood vibe for you (1-5)", 4, 1, 5) / 5.0
        neighborhood_scores[name] = {
            "commute": round(c, 2),
            "grocery": round(g, 2),
            "gym": round(gym, 2),
            "parks": round(p, 2),
            "vibe": round(v, 2),
        }

    # 6. Photo analysis criteria
    print("\n--- Step 6: Photo / Visual Analysis Preferences ---")
    extra_photo = prompt_str("Any visual dealbreakers/must-haves? (e.g. dishwasher, no basement, sunny)", "dishwasher, bright natural light, updated kitchen")
    criteria = [
        "Natural light (large windows, sunlight, unobstructed views vs. courtyard/basement)",
        "Kitchen quality (dishwasher, full-size appliances, counter space, modern finishes)",
        "Overall aesthetics & condition (hardwood floors, layout, renovation quality)",
    ]
    if extra_photo:
        criteria.append(f"Personal photo focus: {extra_photo}")

    # 7. Notion integration
    print("\n--- Step 7: Output Destination ---")
    use_notion = prompt_yes_no("Do you want to sync listings to a Notion database?", default=False)
    notion_cfg = {
        "enabled": use_notion,
        "parent_page_id": "",
        "listings_db_id": "",
        "top_picks_db_id": "",
        "api_version": "2022-06-28",
    }
    if use_notion:
        print("  Great! You can run `python3 scripts/init_notion.py --parent-page-id <PAGE_ID>` next")
        print("  to auto-create the Notion databases, or enter existing IDs now:")
        notion_cfg["parent_page_id"] = prompt_str("  Notion Parent Page ID (optional)", "")
        notion_cfg["listings_db_id"] = prompt_str("  Notion Listings DB ID (optional)", "")
        notion_cfg["top_picks_db_id"] = prompt_str("  Notion Top 3 Picks DB ID (optional)", "")

    config = {
        "profile_name": profile_name,
        "search": {
            "neighborhoods": chosen_neighborhoods,
            "min_beds": min_beds,
            "max_beds": max_beds,
            "max_price": max_price,
            "target_move_in": target_move_in,
            "pages_per_neighborhood": 1,
            "request_delay_seconds": 1.5,
        },
        "anchors": {
            "work": {"label": "Work / Office", "address": work_addr, "notes": ""},
            "grocery": {"label": grocery_label, "locations": []},
            "gym": {"label": gym_label, "locations": []},
            "parks": {
                "label": "Parks & Waterfront",
                "locations": [x.strip() for x in parks_pref.split(",") if x.strip()],
            },
            "custom": [custom_anchor] if custom_anchor else [],
        },
        "weights": weights,
        "neighborhood_scores": neighborhood_scores,
        "noisy_streets": DEFAULT_NOISY_STREETS,
        "photo_analysis": {
            "enabled": True,
            "criteria": criteria,
        },
        "notion": notion_cfg,
    }

    output_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    rubric_path = output_path.parent / "SCORING_RUBRIC.md"
    rubric_path.write_text(render_rubric_md(config), encoding="utf-8")

    print("\n" + "=" * 64)
    print(f"Saved personalized config -> {output_path}")
    print(f"Saved scoring rubric      -> {rubric_path}")
    print("\nYour normalized 100-point weights:")
    for k, v in weights.items():
        if k != "noise_max_penalty":
            print(f"  - {k:20s}: {v:2d} pts")
    print(f"  - {'noise_max_penalty':20s}: {weights['noise_max_penalty']} pts")
    print("\nNext step — run a dry-run search right now:")
    print("  python3 scripts/apt_search.py --dry-run --output-md output/listings.md")
    print("=" * 64 + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Interactive setup questionnaire for nyc-apt-agent")
    parser.add_argument("--output", default="config.json", help="Path to write config JSON (default: config.json)")
    args = parser.parse_args()
    run_wizard(Path(args.output))


if __name__ == "__main__":
    main()
