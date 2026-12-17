# AGENTS.md — Universal Agent Guide (Codex, OpenClaw, Grok, Cursor, etc.)

This repository is designed to be operated by **any AI coding or personal assistant agent** (Claude Code, OpenAI Codex, OpenClaw, Grok, Cursor, Windsurf) as well as directly via CLI.

## Workflow for Agents

1. **Check for `config.json`:**
   - If missing, interview the user using [`QUESTIONNAIRE.md`](./QUESTIONNAIRE.md) — ask what neighborhoods, budget, places they care about (work, grocery, gym, parks, custom anchors), and how they rank each priority (1–5).
   - Generate `config.json` (matching the schema in [`config.example.json`](./config.example.json)) and `SCORING_RUBRIC.md`.
   - Compute realistic `neighborhood_scores` (`0.0` to `1.0`) for each selected neighborhood against the user's exact NYC anchors.

2. **Run the StreetEasy Crawler & Personalized Scorer:**
   ```bash
   python3 scripts/apt_search.py --dry-run --output-md output/listings.md --output-json output/listings.json
   ```
   - Uses pure Python 3.9+ stdlib (no `pip install` needed).
   - Remove `--dry-run` once Notion is configured (`python3 scripts/init_notion.py --parent-page-id <PAGE_ID>`).

3. **Run Vision / Photo QA (Optional but Recommended):**
   - Follow [`skills/apt-qa/SKILL.md`](./skills/apt-qa/SKILL.md) to evaluate listing photos (`photo_url` in `output/listings.json`) for natural light, kitchen finishes, aesthetics, and red flags.
   - Present the **Top 3–5 Picks** with plain-English explanations of *why* each apartment fits the user's priorities.

4. **Skills Included (OpenClaw / Agent Skills compatible):**
   - [`skills/apt-search/SKILL.md`](./skills/apt-search/SKILL.md) — Daily incremental StreetEasy search & Notion sync
   - [`skills/apt-qa/SKILL.md`](./skills/apt-qa/SKILL.md) — Listing photo analysis & data quality audit

## Safety & Privacy

- `config.json` and `.env` are gitignored. Never commit personal addresses, phone numbers, or Notion keys.
- In Notion, never modify a listing's `Status` column after initial creation.
