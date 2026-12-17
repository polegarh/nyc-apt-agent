---
name: apt-qa
description: Vision & data-quality QA agent for NYC apartment listings. Evaluates listing photos (natural light, kitchen, aesthetics, red flags) using multimodal vision and audits listing data quality (link validity, address completeness, price accuracy), updating Notion QA Notes or local reports.
---

# apt-qa (Photo Vision & Data Quality Audit)

Runs after `apt-search` to inspect the **top listings** (e.g., top 10 by `Score /100` or all active Notion listings with `Status != Pass`).

## Part 1: Vision / Photo Analysis

For each top listing that has a `photo_url` (or photos on its listing page), use your vision capability to evaluate the user's `photo_analysis.criteria` from `config.json`:

1. **Natural Light (0–10):** Large/multiple windows, visible sunlight, unobstructed sky/street view vs. brick wall, courtyard, or basement feel.
2. **Kitchen Quality (0–10):** Dishwasher visible, full-size appliances, counter/cabinet space, modern vs. dated finishes.
3. **Aesthetics & Condition (0–10):** Flooring, layout openness, renovation quality, cleanliness, any red flags (weird layout, cramped bathroom, dark hallway).
4. **Personal Must-Haves / Dealbreakers:** Check any custom visual criteria the user specified during onboarding.

Output a concise 2–3 sentence visual takeaway per apartment plus a suggested photo adjustment (`-8` to `+10` pts).

## Part 2: Data Quality Scorecard (100 pts)

| Check | Max Pts | Criteria |
|---|---:|---|
| **Link validity** | 25 | Direct `/building/` or listing URL (25) vs. generic search URL (0) |
| **Address completeness** | 15 | Full street + unit (15), street only (10), vague (5), none (0) |
| **Natural light evidence** | 20 | Confirmed via photo/description (20), inferred from floor (15), unknown (5), dark/basement (0) |
| **Noise assessment** | 15 | Street identified & checked against busy avenues/elevated trains (15) vs. unverified (8) |
| **Price accuracy** | 15 | Base rent + net effective rent confirmed (15) vs. base only (8) |
| **Photos available** | 10 | Photos inspected (10) vs. none available (0) |

### Tiers
- **90–100:** Excellent — high confidence score
- **70–89:** Good — minor gaps, reliable score
- **50–69:** Fair — several unknowns, verify before touring
- **Below 50:** Poor — needs manual research

## Output

- If Notion is enabled, write `Data Quality` (number) and `QA Notes` (visual summary + issues found) to each audited row.
- Otherwise, append a **Top Picks Visual Audit** section to `output/listings.md` and summarize the top 3 recommendations for the user.
