# CLAUDE.md — Instructions for Claude Code

This repository (`nyc-apt-agent`) is a personal NYC apartment hunter powered by StreetEasy search-result scraping, personalized proximity & priority scoring, optional vision-based photo analysis, and Notion (or Markdown/JSON) syncing.

## First-Time User Onboarding (Do This First!)

Check if `config.json` exists in the repo root:
- **If `config.json` does NOT exist:**
  1. Follow [`QUESTIONNAIRE.md`](./QUESTIONNAIRE.md) to run a friendly, conversational interview with the user (2–3 questions at a time).
  2. Ask about their target neighborhoods, budget/bedrooms, move-in date, **proximity anchors** (work/office, grocery like Trader Joe's/Whole Foods, gym like Life Time/Equinox, parks, or custom places), and **priority ranking (1–5)**.
  3. Normalize their priorities into a 100-point rubric and estimate `neighborhood_scores` (`0.0`–`1.0`) for each chosen neighborhood based on real NYC transit/walk times to their anchors.
  4. Write their personalized `config.json` (gitignored) and `SCORING_RUBRIC.md`.
  5. Offer to run a dry-run search immediately:
     ```bash
     python3 scripts/apt_search.py --dry-run --output-md output/listings.md --output-json output/listings.json
     ```

## Running the Search & Photo Analysis

- **Daily / on-demand search (zero pip dependencies):**
  ```bash
  python3 scripts/apt_search.py --config config.json --output-md output/listings.md --output-json output/listings.json
  ```
- **Visual / Photo QA on Top Listings:**
  Read [`skills/apt-qa/SKILL.md`](./skills/apt-qa/SKILL.md). Inspect the `photo_url` images of the top-scored listings (using your multimodal/vision capabilities) to evaluate natural light, kitchen quality, aesthetics, and data quality, then update scores/notes.
- **Notion Setup (Optional):**
  If the user wants Notion syncing, have them add `NOTION_API_KEY` to `.env` (see `.env.example`), share a parent Notion page with their integration, and run:
  ```bash
  python3 scripts/init_notion.py --parent-page-id <PAGE_ID>
  ```

## Important Rules

- **Never commit `config.json` or `.env`** — both are gitignored to keep personal addresses, budgets, and API keys private.
- **Never overwrite the user's `Status` column in Notion** (`To Investigate`, `Interested`, `Loved`, `Pass`) after creation — that column belongs to the human.
- **StreetEasy scraping:** Always use the mobile User-Agent `curl`/`urllib` SRP approach documented in [`references/fetch-guide.md`](./references/fetch-guide.md) with polite delays (`>= 1.5s`).
