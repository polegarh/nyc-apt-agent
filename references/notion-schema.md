# Notion Schema — NYC Apartment Listings

Run `python3 scripts/init_notion.py --parent-page-id <YOUR_PAGE_ID>` to auto-create both databases below and save their IDs to `config.json`.

## 1. NYC Apartment Listings Database

| Property | Type | Notes |
|---|---|---|
| `Name` | title | Street address + unit + neighborhood |
| `Neighborhood` | select | Neighborhood name |
| `Type` | select | `Studio` / `1 Bed` / `2 Bed` / `3+ Bed` |
| `Price` | number (dollar) | Base monthly rent |
| `Net Rent` | number (dollar) | Net effective rent (if concession listed) |
| `Sq Ft` | number | Square footage (if available) |
| `Score /100` | number | Personalized score from your ranked rubric |
| `Data Quality` | number | Filled by `apt-qa` (0–100) |
| `Status` | select | `To Investigate` / `Interested` / `Loved` / `Pass` *(human-owned)* |
| `Link` | url | Direct StreetEasy listing URL |
| `Notes` | rich_text | Auto-scoring breakdown & notes |
| `QA Notes` | rich_text | Vision/photo analysis & QA flags |

## 2. Top 3 Picks Database

| Property | Type | Notes |
|---|---|---|
| `Name` | title | Listing title |
| `Rank` | select | `#1` / `#2` / `#3` |
| `Score /100` | number | Personalized score |
| `Price` | number (dollar) | Monthly rent |
| `Neighborhood` | select | Neighborhood name |
| `Link` | url | Direct StreetEasy URL |
| `Why Top 3` | rich_text | Plain-English summary of why it fits your priorities |
