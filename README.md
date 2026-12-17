# NYC Apartment Agent (`nyc-apt-agent`)

An open-source, AI-agent-ready NYC apartment hunter that scrapes **StreetEasy**, scores every listing out of **100** based on **your personal criteria & proximity anchors** (work/commute, Trader Joe's/Whole Foods, gym like Life Time/Equinox, parks, quiet streets, natural light), evaluates listing photos with vision models, and syncs to **Notion** or local **Markdown/JSON**.

Works out of the box with **Claude Code**, **OpenAI Codex**, **OpenClaw**, **Grok**, **Cursor**, or directly from the command line — with **zero `pip install` dependencies** (Python 3.9+ stdlib only).

## Why This Is More Than Just a Scraper

Most apartment scrapers stop at the basics — price, bedrooms, square footage, and a link. When you're actually living in a NYC apartment, those numbers miss the things that make or break daily life.

`nyc-apt-agent` was built to reflect **real personal standards** — and let you tune it to yours:

- **Natural Light:** Infers floor height and exposure from unit clues and uses multimodal vision to check listing photos for real sunlight and open views vs. dark ground-floor, basement, or brick-wall courtyard units.
- **Quality of Finishing & Kitchen:** Evaluates photos for renovation quality, hardwood floors, layout, counter space, and kitchen details (like whether there's a dishwasher or cramped/dated appliances) — not just a checkbox.
- **Street & Transit Noise:** Penalizes loud commercial avenues, nightlife corridors, highways, and elevated-train proximity while rewarding quiet residential side streets.
- **Your Real-Life Proximity Anchors:** Scores every listing around the places *you* actually go every week — your commute to work, your grocery store (Trader Joe's, Whole Foods, etc.), your gym (Life Time, Equinox, etc.), and nearby parks/waterfront.
- **Your Ranked Priorities:** Through the onboarding questionnaire, you rank what matters most to you so the 100-point score reflects *your* taste, not a generic filter.

## What It Looks Like in Notion

![NYC Apartment Listings in Notion](./docs/notion-example.png)

- **Explore a real 148-listing export / Notion CSV template:** [`examples/nyc-apartment-listings-sample.csv`](./examples/nyc-apartment-listings-sample.csv) (see [`examples/README.md`](./examples/README.md) to import it directly into Notion).

---

## Quick Start with an AI Agent (Recommended)

Clone the repo and open it in **Claude Code**, **OpenAI Codex**, **OpenClaw**, **Cursor**, or paste the repo into **Grok** / any AI assistant, then say:

> **"Help me set up my NYC apartment search using QUESTIONNAIRE.md, rank my priorities, and run my first StreetEasy search."**

Your agent will automatically read [`CLAUDE.md`](./CLAUDE.md) / [`AGENTS.md`](./AGENTS.md) and [`QUESTIONNAIRE.md`](./QUESTIONNAIRE.md), interview you in a friendly conversation, turn your ranked priorities into a personalized 100-point `config.json`, run the StreetEasy crawler, and optionally inspect photos of the top listings with vision AI.

---

## Quick Start via CLI (No AI Agent Required)

```bash
git clone https://github.com/polegarh/nyc-apt-agent.git
cd nyc-apt-agent

# 1. Answer the friendly questionnaire & rank your priorities
python3 scripts/setup_wizard.py

# 2. Run a dry-run search and export ranked listings to Markdown + JSON
python3 scripts/apt_search.py --dry-run --output-md output/listings.md --output-json output/listings.json
```

---

## How It Works

### 1. Friendly Onboarding Questionnaire & Priority Ranking
Run `python3 scripts/setup_wizard.py` (or let your AI agent interview you via [`QUESTIONNAIRE.md`](./QUESTIONNAIRE.md)):
- **Basics:** Target NYC neighborhoods (with optional street caps like *Upper East Side max 86th St*), bedroom range (Studio–3+BR), max budget, and target move-in date.
- **Proximity Anchors:** Your real-world places — work/school commute, favorite grocery store (Trader Joe's, Whole Foods, Wegmans, etc.), gym (Life Time, Equinox, Crunch, etc.), parks/waterfront, or custom anchors.
- **Priority Ranking (1–5):** Rate how much each factor matters to you. The wizard automatically normalizes your ratings into a **100-point personalized scoring rubric** (`config.json` + `SCORING_RUBRIC.md`).
- **Privacy first:** `config.json` and `.env` are gitignored so your personal addresses, budget, and API keys stay strictly on your machine.

### 2. StreetEasy Search Crawler & Personalized Scorer
[`scripts/apt_search.py`](./scripts/apt_search.py) fetches StreetEasy search result pages using a mobile User-Agent and parses both Next.js RSC payloads and JSON-LD fallback blocks. Every listing is scored out of 100 against your custom weights and sorted best-first.

### 3. Vision / Photo Analysis & QA (`apt-qa`)
[`skills/apt-qa/SKILL.md`](./skills/apt-qa/SKILL.md) lets any multimodal AI agent inspect listing photos for:
- **Natural light** (sunlight, window size, unobstructed views vs. courtyard/basement)
- **Kitchen quality** (dishwasher, full-size appliances, counter space)
- **Aesthetics & red flags** (flooring, layout, renovation condition)
- **Data quality score (0–100)** (link validity, address completeness, price accuracy)

### 4. Optional Notion Sync (One-Command Setup)
Want a daily-updated Notion board with `Status` (`To Investigate` / `Interested` / `Loved` / `Pass`), `Score /100`, `QA Notes`, and `Top 3 Picks`?

1. Create an internal integration at [notion.so/my-integrations](https://www.notion.so/my-integrations) and share a parent Notion page with it.
2. Copy `.env.example` to `.env` and set `NOTION_API_KEY`.
3. Auto-create the databases and wire them into `config.json`:
   ```bash
   python3 scripts/init_notion.py --parent-page-id <YOUR_NOTION_PAGE_ID>
   ```
4. Sync listings:
   ```bash
   python3 scripts/apt_search.py
   ```
   *(The `Status` column belongs to you — the script never overwrites it and only removes stale listings that you marked `Pass`.)*

---

## Repository Structure

```text
nyc-apt-agent/
├── README.md                  # You are here
├── QUESTIONNAIRE.md           # Conversational onboarding interview for AI agents
├── CLAUDE.md                  # Auto-loaded instructions for Claude Code
├── AGENTS.md                  # Auto-loaded instructions for Codex / OpenClaw / Grok / Cursor
├── config.example.json        # Example personalized config & weights
├── .env.example               # Optional Notion API key template
├── scripts/
│   ├── setup_wizard.py        # Interactive CLI questionnaire + 100-pt rubric generator
│   ├── apt_search.py          # StreetEasy crawler, scorer, Notion sync & Markdown/JSON export
│   └── init_notion.py         # One-command Notion database creator
├── skills/
│   ├── apt-search/SKILL.md    # OpenClaw / Agent Skill for daily apartment sync
│   └── apt-qa/SKILL.md        # OpenClaw / Agent Skill for vision photo analysis & QA
├── docs/
│   └── notion-example.png     # Screenshot of the populated Notion tracker
├── examples/
│   ├── README.md              # How to preview/import the Notion CSV template
│   └── nyc-apartment-listings-sample.csv  # Real 148-listing Notion export sample
├── references/
│   ├── fetch-guide.md         # StreetEasy SRP scraping & slug reference
│   └── notion-schema.md       # Notion database schema reference
└── tests/
    └── test_apt_search.py     # Unit tests (python3 -m unittest)
```

---

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT — see [`LICENSE`](./LICENSE).
