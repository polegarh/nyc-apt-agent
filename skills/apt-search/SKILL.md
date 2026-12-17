---
name: apt-search
description: Personalized NYC apartment search tracker. Searches StreetEasy for listings matching the user's neighborhoods, bedroom count, and budget from config.json, scores every listing out of 100 based on their ranked priorities and proximity anchors (work, grocery, gym, parks, noise, light), and syncs to Notion or local Markdown/JSON.
---

# apt-search

Config-driven NYC apartment search and tracker.

## Prerequisites

1. A personalized `config.json` in the repo root.
   - If missing, walk the user through `QUESTIONNAIRE.md` (or run `python3 scripts/setup_wizard.py`) to generate `config.json` and `SCORING_RUBRIC.md`.
2. Optional Notion sync: `NOTION_API_KEY` in `.env` and database IDs populated via `python3 scripts/init_notion.py --parent-page-id <PAGE_ID>`.

## Workflow

1. **Run the scraper & scorer:**
   - Local / preview mode:
     ```bash
     python3 scripts/apt_search.py --dry-run --output-md output/listings.md --output-json output/listings.json
     ```
   - Notion sync mode (when `notion.enabled` is `true`):
     ```bash
     python3 scripts/apt_search.py --output-md output/listings.md --output-json output/listings.json
     ```
2. **Respect user ownership of Status:**
   - New listings are created with `Status = "To Investigate"`.
   - Never overwrite `Status` after creation.
   - Only remove stale listings (gone from StreetEasy) when `Status == "Pass"`. Leave `To Investigate`, `Interested`, and `Loved` untouched.
3. **Summarize results:**
   - Report how many listings were found, how many are new, and highlight the **Top 3 Picks** with their score breakdown and direct StreetEasy links.
   - Offer to run `apt-qa` (photo/vision audit) on the top picks.

See `references/fetch-guide.md` and `references/notion-schema.md` for technical details.
