# nyc-apt-agent

I built this when I was apartment hunting in NYC and got tired of checking StreetEasy every day and mentally doing the same math over and over.

Most apartment scrapers just pull price, bedrooms, and a link. That's not really how you pick a place to live. When I'm looking at an apartment, I care about whether it actually gets sunlight, how nice the kitchen and finishes look in the photos, whether the street is loud at night, and how annoying the walk is to work, Trader Joe's, or my gym. I hadn't seen a scraper that cared about any of that, so I wired one up to score listings against my own standards and drop everything into Notion.

I cleaned it up and open-sourced it so you can plug in your own neighborhoods, budget, and priorities. You can run it from the terminal or just hand the repo to Claude Code, Codex, OpenClaw, Grok, or Cursor and let it interview you to set everything up.

![NYC Apartment Listings in Notion](./docs/notion-example.png)

If you want to poke around a real output first, there's a 148-listing export in [`examples/nyc-apartment-listings-sample.csv`](./examples/nyc-apartment-listings-sample.csv) (you can also import it straight into Notion; see [`examples/README.md`](./examples/README.md)).

## Using it with an AI agent (easiest way)

Clone the repo, open it in Claude Code, Codex, OpenClaw, Cursor, or drop it into Grok, and say:

> "Help me set up my NYC apartment search using QUESTIONNAIRE.md, rank my priorities, and run my first StreetEasy search."

It will ask you a few quick questions about where you want to live, what places you go to every week, and what matters most to you (light, price, commute, quiet street, grocery/gym distance, etc.). From there it writes a local `config.json` (gitignored so your personal stuff stays on your machine), scrapes StreetEasy, scores everything out of 100, and can look through the listing photos to judge natural light, kitchen setup, and finishes.

## Running it yourself (CLI)

Only requires Python 3.9+ (no `pip install` needed).

```bash
git clone https://github.com/polegarh/nyc-apt-agent.git
cd nyc-apt-agent

# 1. Answer a few questions and rank what matters to you
python3 scripts/setup_wizard.py

# 2. Run a dry-run search and save results locally
python3 scripts/apt_search.py --dry-run --output-md output/listings.md --output-json output/listings.json
```

## What it actually scores

When you run the questionnaire, you rate each factor from 1 to 5 and it builds a 100-point rubric around your answers:

- **Light:** checks floor/unit hints (flags basement/ground-floor places, boosts higher floors) and, when you run the photo QA step, looks at the listing photos for real sunlight and open windows.
- **Finishes & kitchen:** uses vision QA (`skills/apt-qa/SKILL.md`) to look at the photos for things like renovation quality, hardwood floors, layout, counter space, and dishwashers.
- **Noise:** docks points for loud avenues, nightlife strips, highways, and elevated trains so quiet side streets float to the top.
- **Commute & daily spots:** scores neighborhoods based on your own work address, grocery store (Trader Joe's, Whole Foods, etc.), gym (Life Time, Equinox, etc.), and nearby parks.
- **Price & move-in timing:** rewards listings well under your max budget and closer to your target move-in date.

## Syncing to Notion (optional)

If you want a Notion board like the screenshot above instead of local Markdown/JSON:

1. Create a Notion integration at [notion.so/my-integrations](https://www.notion.so/my-integrations) and share a parent Notion page with it.
2. Copy `.env.example` to `.env` and add your `NOTION_API_KEY`.
3. Create the databases automatically:
   ```bash
   python3 scripts/init_notion.py --parent-page-id <YOUR_NOTION_PAGE_ID>
   ```
4. Run a sync:
   ```bash
   python3 scripts/apt_search.py
   ```

The `Status` column (`To Investigate`, `Would tour`, `Loved`, `Pass`) is yours. The script never overwrites it, and when a listing disappears from StreetEasy it only cleans up ones you already marked `Pass`.

## Repo layout

```text
nyc-apt-agent/
├── QUESTIONNAIRE.md        # Conversational setup questions for AI agents
├── CLAUDE.md / AGENTS.md   # Instructions for Claude Code, Codex, OpenClaw, Grok, Cursor
├── config.example.json     # Sample config & weights
├── scripts/
│   ├── setup_wizard.py     # Interactive terminal questionnaire
│   ├── apt_search.py       # StreetEasy scraper, scorer, Notion sync & Markdown/JSON export
│   └── init_notion.py      # Creates the Notion databases for you
├── skills/
│   ├── apt-search/SKILL.md # Daily apartment search skill
│   └── apt-qa/SKILL.md     # Photo review & listing data-quality audit skill
├── docs/
│   └── notion-example.png
├── examples/
│   └── nyc-apartment-listings-sample.csv
└── tests/
    └── test_apt_search.py
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT ([`LICENSE`](./LICENSE))
