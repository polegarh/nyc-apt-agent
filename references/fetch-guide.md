# StreetEasy Fetch Guide

StreetEasy is a Next.js application with bot protection on individual listing detail pages. **Search Results Pages (SRPs)** can be fetched reliably with a mobile User-Agent and polite rate limiting.

## Fetching an SRP

```bash
curl -s "https://streeteasy.com/for-rent/{neighborhood-slug}/price:-{max_price}|beds:{min_beds}-{max_beds}?sort_by=listed_desc&page=1" \
  -H "User-Agent: Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1" \
  -H "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8" \
  -H "Accept-Language: en-US,en;q=0.9" \
  --compressed
```

## Parsing Strategy (`scripts/apt_search.py`)

1. **Primary — Next.js RSC Payload (`self.__next_f.push`):**
   Extracts `urlPath`, `price`, `netEffectivePrice`, `bedroomCount`, `displayUnit`, `street`, `availableAt`, `livingAreaSize`, `savedCount`, and lead photo URL.
2. **Fallback — JSON-LD (`<script type="application/ld+json">`):**
   Parses `ApartmentComplex` objects in `@graph` for street address, price, URL, and lead photo URL.

## Common NYC Neighborhood Slugs

| Neighborhood | StreetEasy Slug |
|---|---|
| West Village | `west-village` |
| Greenwich Village | `greenwich-village` |
| East Village | `east-village` |
| Chelsea | `chelsea` |
| Flatiron | `flatiron` |
| SoHo | `soho` |
| Tribeca | `tribeca` |
| Lower East Side | `lower-east-side` |
| Upper East Side | `upper-east-side` |
| Upper West Side | `upper-west-side` |
| Williamsburg | `williamsburg` |
| Greenpoint | `greenpoint` |
| Brooklyn Heights | `brooklyn-heights` |
| Park Slope | `park-slope` |
| Long Island City | `long-island-city` |
| Astoria | `astoria` |

## Polite Scraping

- Keep `request_delay_seconds >= 1.5` between requests.
- If a response is under 1,000 bytes, it is likely a temporary bot block — back off and retry later.
