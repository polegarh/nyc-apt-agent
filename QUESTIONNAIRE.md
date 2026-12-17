# Friendly Apartment Search Onboarding Questionnaire

> **For AI Agents (Claude Code, OpenAI Codex, OpenClaw, Grok, Cursor, etc.):**
> If the user has not created a `config.json` yet, walk them through this friendly questionnaire conversationally (2–3 questions at a time so it doesn't feel like a tax form!). Then generate their personalized `config.json` and `SCORING_RUBRIC.md`, and offer to run a dry-run search right away.
>
> **For Humans (CLI):**
> You can also run the interactive terminal version at any time:
> ```bash
> python3 scripts/setup_wizard.py
> ```

---

## Part 1: The Basics

1. **Which NYC neighborhoods are you considering?**
   - Common options: West Village, Greenwich Village, East Village, Chelsea, Flatiron, SoHo, Tribeca, Lower East Side, Upper East Side, Upper West Side, Hell's Kitchen, Midtown, Williamsburg, Greenpoint, Brooklyn Heights, Cobble Hill, Park Slope, Astoria, Long Island City.
   - Any hard boundaries? (e.g., *"Upper East Side, but nothing above 86th St"* or *"Williamsburg near the Bedford L"*)

2. **What apartment size and max monthly budget?**
   - Bedrooms: Studio (`0`), 1 Bed (`1`), 2 Bed (`2`), 3+ Bed (`3`) — can be a range like Studio–1BR (`0` to `1`).
   - Max monthly rent (e.g., `$3,500`, `$4,200`, `$5,000`).

3. **When are you hoping to move in?**
   - Target move-in date (e.g., `2026-06-01`) or "flexible".

---

## Part 2: Places You Care About (Proximity Anchors)

Ask the user for the real places they actually go to every week so we can score every neighborhood and listing against *their* life:

4. **Work / School / Daily Commute:**
   - Where do you commute to? (Address, cross streets, or neighborhood — or "fully remote"!)
   - What's your ideal commute time? (e.g., under 20 min, under 30 min)

5. **Grocery Store(s):**
   - Do you care about being close to a specific grocery store? (e.g., Trader Joe's, Whole Foods, Wegmans, Fairway, local markets)

6. **Gym / Fitness:**
   - Any specific gym or studio you go to? (e.g., Life Time, Equinox, Crunch, Barry's, climbing gym, running path)

7. **Parks, Waterfront & Anything Else:**
   - Do you want to be near a park or waterfront?
   - Any other anchor? (e.g., partner's neighborhood, subway line, dog park, favorite cafes)

---

## Part 3: Rank What Matters Most to You

Ask the user to **rank or rate (1–5)** how important each factor is to them:

| Factor | Ask: How important is this? (1 = don't care, 5 = dealbreaker) |
|---|---|
| **Commute to work/school** | e.g., 5/5 |
| **Price / value for money** | e.g., 5/5 |
| **Natural light & floor height** | e.g., 4/5 |
| **Grocery proximity** | e.g., 3/5 |
| **Gym / fitness proximity** | e.g., 3/5 |
| **Parks / waterfront** | e.g., 2/5 |
| **Neighborhood vibe / preference** | e.g., 4/5 |
| **Quiet street / low noise** | e.g., 4/5 |
| **Move-in timing match** | e.g., 2/5 |

**Normalization rule for agents:**
Convert the user's 1–5 ratings (excluding noise, which is a penalty from `0` to `-10`) into positive weights that sum to **100 points**.
For example: `weight_i = round(100 * rating_i / sum(all_ratings))`.

Then, for each chosen neighborhood, estimate normalized sub-scores (`0.0` to `1.0`) in `neighborhood_scores` based on actual NYC geography relative to the user's specific anchors:
- `commute`: `1.0` = <15 min, `0.8` = 15–25 min, `0.6` = 25–35 min, `0.35` = 35+ min
- `grocery`: `1.0` = <5 min walk, `0.8` = 5–10 min, `0.5` = 10–15 min, `0.3` = 15+ min
- `gym`: `1.0` = <5 min walk, `0.8` = 5–10 min, `0.5` = 10–15 min, `0.3` = 15+ min
- `parks`: `1.0` = <5 min walk to major park/waterfront, `0.7` = 5–10 min, `0.4` = farther
- `vibe`: Reflects the user's own preference ranking of their chosen neighborhoods (`1.0` = top choice, `0.7` = backup)

---

## Part 4: Listing Photos & Dealbreakers

8. **Photo / Vision Analysis preferences:**
   - What should an AI vision model look for in listing photos?
   - Defaults: natural light, modern kitchen / dishwasher, hardwood floors, room layout, red flags (tiny windows, basement feel, cramped kitchen).
   - Ask if they have any personal must-haves or dealbreakers (e.g., *dishwasher required*, *in-unit laundry*, *no ground floor*, *dog friendly*, *elevator*).

---

## Part 5: Where Should Listings Go?

9. **Output destination:**
   - **Option A — Local Markdown + JSON (Zero setup):** Ready immediately in `output/listings.md` and `output/listings.json`.
   - **Option B — Notion Database:** Syncs daily into a Notion table with `Status` (`To Investigate` / `Interested` / `Pass`), `Score /100`, `Top 3 Picks`, and `QA Notes`.
     - If they pick Notion, guide them to set `NOTION_API_KEY` in `.env` and run `python3 scripts/init_notion.py --parent-page-id <PAGE_ID>` to auto-create the databases!

---

## Done! Next Steps After Generating `config.json`

1. Save `config.json` (gitignored so personal info stays local).
2. Run a quick test:
   ```bash
   python3 scripts/apt_search.py --dry-run --output-md output/listings.md
   ```
3. Show the user their top-scored listings and offer to run photo/visual analysis (`skills/apt-qa/SKILL.md`) on the top 5–10 picks!
