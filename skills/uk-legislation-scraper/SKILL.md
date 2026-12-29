---
name: uk-legislation-scraper
description: Search and export UK statutory instruments from legislation.gov.uk through the UK Legislation Scraper Apify Actor. Returns one flat JSON row per record with identifier, title, summary, published_at, updated_at, legislation_type and canonical legislation_url for title queries such as environment, data protection or climate. Use for UK regulation research, policy monitoring, compliance tracking, legal research, civic dashboards and structured exports. The Actor reads the uksi and wsi statutory instrument feed only, not primary Acts, and returns at most 20 rows per run; maxResults caps the slice and the bundled CLI prints JSON with local filters.
license: MIT
---

# UK Legislation Scraper

## What does this skill return?

[UK Legislation Scraper - Acts and Instruments](https://apify.com/benthepythondev/uk-legislation-scraper) is an Apify Actor that queries the public legislation.gov.uk CSV feed (`https://www.legislation.gov.uk/uksi/data.csv?title=<query>`) and returns one flat JSON row per record. Each row carries `identifier`, `title`, `summary`, `published_at`, `updated_at`, `legislation_type`, `legislation_url`, `source` and `scraped_at`.

Use it when a task asks for UK statutory instrument search, regulation tracking, policy monitoring, compliance research or structured exports by title keyword. The Actor reads only the `uksi` feed, which contains UK statutory instruments (`uksi` IDs) and Welsh statutory instruments (`wsi` IDs). It does not fetch primary Acts from `ukpga`, does not search summary text and saves at most 20 rows per run, because the feed's first page holds 20 rows. Verified against live Actor id `HcJWiZrkcnlFMdnb2` and build `1.0.6` on 2026-12-29.

## When to use this skill

- Find UK statutory instruments whose title contains words such as `environment`, `data protection` or `climate`.
- Export normalized rows with stable legislation.gov.uk identifiers and publication or update timestamps.
- Monitor a saved query and compare `identifier`, `updated_at` and `legislation_type` between runs.
- Feed a spreadsheet, database, dashboard or agent workflow with clean JSON rows.

## When not to use it

- **Primary Acts:** the Actor only queries `/uksi/data.csv`. It does not return UK Public General Acts from `/ukpga/data.csv`, Scottish instruments, Northern Ireland rules or EU-derived legislation.
- **More than 20 rows per query:** the Actor reads page 1 only. For a complete result set, page the direct legislation.gov.uk feed or split the query into narrower terms.
- **Full-text legal research:** the feed matches words in titles, not the body of an Act or instrument. Read the linked authoritative page before relying on a provision.
- **Legal advice:** rows are structured metadata and summaries from the publisher. Verify consequential compliance or legal decisions against legislation.gov.uk and a qualified professional.

## Output fields

| Field | Type | Meaning |
| --- | --- | --- |
| `identifier` | string | Full legislation URI from the feed `ID` column, e.g. `http://www.legislation.gov.uk/id/uksi/2026/1291` |
| `title` | string | Instrument title from `TITLE` |
| `summary` | string or null | Plain-text summary from `SUMMARY`; empty values become `null` |
| `published_at` | string or null | Publication timestamp from `PUBLISHED`, e.g. `2026-12-09T03:05:58.899378Z` |
| `updated_at` | string or null | Last update timestamp from `UPDATED`, e.g. `2026-12-28T00:10:00Z` |
| `legislation_type` | string or null | Feed `DocumentMainType`, e.g. `UnitedKingdomStatutoryInstrument` or `WelshStatutoryInstrument` |
| `legislation_url` | string or null | XHTML default view link when present, otherwise the feed `LINK` value, e.g. `http://www.legislation.gov.uk/uksi/2026/1291/made/data.htm` |
| `source` | string | Always `legislation.gov.uk` |
| `scraped_at` | string | ISO 8601 UTC timestamp written by the Actor for each row |

Full column mapping and a live row are in [references/output-fields.md](references/output-fields.md).

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/account/integrations) and export it as `APIFY_TOKEN`, or sign in with the Apify CLI (`apify login`).
2. Install this skill:

```bash
npx skills add benthepythondev00/uk-legislation-scraper-skill --skill uk-legislation-scraper -y
```

3. Or connect to the Actor directly through the Apify MCP server:

`https://mcp.apify.com/?tools=benthepythondev/uk-legislation-scraper`

## What does a run cost?

The Actor uses pay-per-event pricing effective `2026-07-18T23:05:19.000Z`. The public Store API and markdown twin list four plan tiers and the markdown shows `from $1.60 / 1,000 results` (the Gold rate). The authenticated owner pricing record also declares Platinum and Diamond rates.

| Plan | Per saved row | Per Actor Start event |
| --- | --- | --- |
| Free | `$0.002` | `$0.00005` |
| Bronze | `$0.0018` | `$0.000045` |
| Silver | `$0.0017` | `$0.0000425` |
| Gold | `$0.0016` | `$0.00004` |
| Platinum (owner record) | `$0.0015` | `$0.0000375` |
| Diamond (owner record) | `$0.0014` | `$0.000035` |

On the Apify Free plan a 3-row default run costs `$0.00605` (`3 x $0.002 + $0.00005`), a 20-row query costs `$0.04005`, and `maxResults: 1000` still saves at most 20 rows, so its worst case is `$0.04005`. A zero-row run fails and charges the `$0.00005` start event only. The start event is one per GB of memory with a minimum of one; build `1.0.6` allows 512 to 1024 MB, so a run bills one start event. State the estimate before the first paid run and set `maxTotalChargeUsd` on the request. The bundled script computes the cap and adds a `$0.001` buffer.

## Verified limits and traps

Eight behaviors were checked against the live Actor and the live legislation.gov.uk feed on 2026-12-29:

1. **The feed is statutory instruments only, not Acts.** `uksi/data.csv?title=environment` returned 20 rows with IDs under `uksi/` and `wsi/` and `DocumentMainType` `UnitedKingdomStatutoryInstrument` or `WelshStatutoryInstrument`. The separate `ukpga/data.csv?title=environment` returned 6 primary Acts such as Environment Act 2021 (`UnitedKingdomPublicGeneralAct`). The Live Store title says Acts and Instruments, but the Actor never calls the `ukpga` feed.
2. **Only page 1 of 20 rows is read.** Every observed feed response held at most 20 rows. The Actor applies `maxResults` as `rows[:maxResults]` and sends no `page` parameter. On 2026-12-29 `title=environment` page 1 held IDs `2026/492` through `2023/381` (20 rows), `page=2` held `2023/341` through `2019/1350` (20 rows) and `page=3` reached `wsi/2017/633`; `pageSize` and `perPage` had no effect. Ask for `maxResults` up to 20; larger values cannot return extra rows.
3. **Title matching is word-based, not a strict phrase search.** `title=data protection` returned 20 rows: 18 titles contained "data protection" and 2, such as "The Protection of Freedoms Act 2012 ... Biometric Data", contained both words separately. Query words match titles case-insensitively. `summary` is returned but not searched. The nonsense query `zzzznotexist` returned HTTP 200 with 0 rows.
4. **CloudFront WAF challenge can return HTTP 202 with 0 bytes.** Plain clients saw `x-amzn-waf-action: challenge` after repeated requests on 2026-12-29, while browser TLS impersonation returned HTTP 200. The Actor retries with curl TLS and up to five rotating Apify Proxy routes. Live runs on 2026-12-29 took 2.8 to 4.2 seconds; one run on 2026-12-22 took 61.5 seconds. Keep the default 300 second timeout.
5. **Zero matching rows fail the run.** Live run `zt3RfQPlVquvUbEzu` with `{"query":"zzzznotexist","maxResults":3}` ended `FAILED` with exit code 91, an empty dataset `aq0Kaw6b7SlblJAAK` and the error `legislation.gov.uk returned no matching records. Check the input filters and try again.` It charged `apify-actor-start: 1` and `apify-default-dataset-item: 0`. If every direct and proxy request receives the WAF challenge, the run fails earlier with `legislation.gov.uk did not return a usable response after retries.`, still after the start event.
6. **Omitted `query` falls back to `environment`.** A live run with input `{"maxResults":3}` stored `{"maxResults":3,"query":"environment"}` and returned the same 3 environment rows as the explicit default (run `BUCRjJtdCipy9Kv2X`, dataset `A0xwCFplIJx9PsNdW`). `maxResults` clamps to 1 to 1000 and defaults to 3 when omitted or 0.
7. **`summary` can be `null` and `legislation_url` falls back to `/made`.** In the default run, row 3 (`2025/997`) had `summary: null` and `legislation_url: http://www.legislation.gov.uk/uksi/2025/997/made` because the feed XHTML link column was blank. Rows with an XHTML link use `.../made/data.htm`. Both URLs answered HTTP 200 on 2026-12-29 and redirect to HTTPS.
8. **`identifier` is a full URI, not a slug.** Values look like `http://www.legislation.gov.uk/id/uksi/2026/1291`. Observed `legislation_type` values are `UnitedKingdomStatutoryInstrument` and `WelshStatutoryInstrument`. The Actor does not filter by type or date; the bundled CLI applies local `--legislation-type`, `--contains`, `--published-after`, `--published-before`, `--has-summary`, `--dedupe-by-id`, `--sort` and `--top` filters after the paid call.

## Quick start with the bundled script

The script uses only the Python standard library.

```bash
export APIFY_TOKEN=...
python3 skills/uk-legislation-scraper/scripts/query_uk_legislation.py \
  --query "data protection" --max-results 20
```

Preview the request and charge cap without spending:

```bash
python3 skills/uk-legislation-scraper/scripts/query_uk_legislation.py \
  --query "data protection" --max-results 20 --dry-run
```

Filter returned rows locally without extra Actor cost:

```bash
python3 skills/uk-legislation-scraper/scripts/query_uk_legislation.py \
  --query "data protection" --max-results 20 \
  --legislation-type UnitedKingdomStatutoryInstrument \
  --published-after 2025-01-01 --contains "act 2018" \
  --sort published-desc --top 5 --output rows.json
```

Useful flags: `--query`, `--max-results` (1 to 1000, default 3), `--legislation-type`, `--contains`, `--published-after`, `--published-before` (`YYYY-MM-DD`), `--has-summary`, `--dedupe-by-id`, `--sort` (`source`, `published-desc`, `published-asc`, `updated-desc`, `updated-asc`, `title`), `--top`, `--max-charge-usd`, `--timeout`, `--output`, `--dry-run`. Local filters run after the Actor returns rows and do not lower its charge.

## Actor inputs

The Actor reads two optional keys (see [references/actor-inputs.md](references/actor-inputs.md)):

| Key | Type | Default | Notes |
| --- | --- | --- | --- |
| `query` | string | `environment` | Words searched in legislation titles; sent as the feed `title` parameter. An explicit empty string removes the parameter in the Actor source |
| `maxResults` | integer | `3` | Clamped to 1 to 1000 and applied as `rows[:maxResults]`; the feed page 1 holds at most 20 rows |

Direct synchronous API example:

```bash
curl -sS -X POST \
  "https://api.apify.com/v2/acts/benthepythondev~uk-legislation-scraper/run-sync-get-dataset-items?timeout=300&maxTotalChargeUsd=0.04105&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"data protection","maxResults":20}'
```

Put `maxTotalChargeUsd` in the URL query string, never in the JSON body. See [references/legislation-gov-uk-feed.md](references/legislation-gov-uk-feed.md) for feed columns, pagination, Acts coverage, WAF behavior and reuse terms.

## Workflow

1. Pick a short title query. Start with one or two words and check that the returned titles match the topic.
2. Estimate the cost from `min(maxResults, 20) * $0.002 + $0.00005` on the Free plan, state it, and run with `maxTotalChargeUsd` set.
3. Count the rows. Twenty rows means the feed page is full and more matches may exist; page the direct feed or run narrower queries for wider coverage.
4. Use `identifier` for deduplication and joins, and `published_at`, `updated_at` and `legislation_type` for filtering and trend tables.
5. Open `legislation_url` to verify a provision, and cite `https://www.legislation.gov.uk/` with its Open Government Licence v3.0 attribution.
6. For monitoring, save an Apify Task with the same input and diff `identifier`, `updated_at` and `legislation_type` between runs.

## References

- [references/actor-inputs.md](references/actor-inputs.md): input keys, request mapping, retries, live run ids and cost math.
- [references/output-fields.md](references/output-fields.md): every output field, CSV column source, null handling and live sample rows.
- [references/legislation-gov-uk-feed.md](references/legislation-gov-uk-feed.md): feed columns, query matching, 20-row pages, uksi versus ukpga coverage, WAF notes, licence and monitoring recipe.
- [examples/input-sample.json](examples/input-sample.json): runnable Actor input for the committed 20-row sample.
- [examples/real-sample-output.json](examples/real-sample-output.json): 20 live rows from run `JA96X51jdBbbjXyWD`.

## Attribution

Built by Ben ([benthepythondev on Apify](https://apify.com/benthepythondev)). Live Actor, pricing and input schema: [UK Legislation Scraper - Acts and Instruments on Apify](https://apify.com/benthepythondev/uk-legislation-scraper). Connect through MCP: https://mcp.apify.com/?tools=benthepythondev/uk-legislation-scraper.

Related Apify Actors: [UK Parliament Bills Scraper](https://apify.com/benthepythondev/uk-parliament-bills-scraper), [UK Food Hygiene Scraper](https://apify.com/benthepythondev/uk-food-hygiene-scraper), [UK Police Crime Scraper](https://apify.com/benthepythondev/uk-police-crime-scraper), [UK Postcodes Scraper](https://apify.com/benthepythondev/uk-postcodes-scraper).

The Actor and this skill are independent and not affiliated with The National Archives or legislation.gov.uk. legislation.gov.uk content is published under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) except where otherwise stated; keep attribution and source links when reusing rows.
