# Notion Database Example & CSV Template

Want to see what a real populated Notion database looks like — or import the exact table layout into your own Notion workspace in seconds?

![NYC Apartment Listings in Notion](../docs/notion-example.png)

## Files

- [`nyc-apartment-listings-sample.csv`](./nyc-apartment-listings-sample.csv) — Real sanitized export of 148 scored NYC StreetEasy listings across Chelsea, West Village, Greenwich Village, East Village, Upper East Side, and Williamsburg.

## Columns Included

| Column | Purpose |
|---|---|
| `Name` | Street address + unit + neighborhood |
| `Score /100` | Personalized score out of 100 based on your ranked rubric |
| `Commute Score` | `Excellent` / `Good` / `Fair` commute to your work anchor |
| `TJs Proximity` / `Grocery Proximity` | Distance to your preferred grocery store |
| `LifeTime Proximity` / `Gym Proximity` | Distance to your preferred gym |
| `Park/Waterfront` | Proximity to major parks or waterfront |
| `Natural Light` | High-floor/corner/vision-confirmed light assessment |
| `Noise Level` & `Noise Penalty` | Quiet residential vs. busy avenue / nightlife / elevated train |
| `Price` & `Net Rent` | Base rent and net effective rent after concessions |
| `Value` | `Excellent` / `Good` / `Fair` price-to-value rating |
| `Kitchen` & `Aesthetics` | Evaluated by the vision QA agent (`apt-qa`) |
| `Data Quality` & `QA Notes` | Listing completeness score (0–100) + missing-info flags |
| `Status` | Human-owned workflow column (`To Investigate`, `Would tour`, `Loved`, `Pass`) |
| `Why` & `Notes` | Plain-English summary & score breakdown |
| `Link` | Direct StreetEasy listing URL |

## Quick Import into Notion

1. Open Notion and create a new page (e.g., **Apartment Search**).
2. Click `•••` (top right) → **Import** → **CSV**, and select [`nyc-apartment-listings-sample.csv`](./nyc-apartment-listings-sample.csv).
3. Delete the sample rows once you've explored the schema, or use `python3 scripts/init_notion.py --parent-page-id <PAGE_ID>` to create a fresh empty database automatically.
