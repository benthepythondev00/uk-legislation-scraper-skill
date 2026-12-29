# UK Legislation Scraper: Agent Skill (SKILL.md + CLI) for coding agents

UK Legislation Scraper is an Apify Actor that queries the public legislation.gov.uk CSV feed (`https://www.legislation.gov.uk/uksi/data.csv?title=<query>`) and returns one flat JSON row per statutory instrument with identifier, title, summary, publication and update timestamps, legislation type and canonical link. This repository packages the Actor as a portable agent skill (`skills/uk-legislation-scraper/SKILL.md`) so Claude Code, Cursor, Codex, Gemini CLI and other agents that load Agent Skills can search UK statutory instruments and export structured rows without writing feed client code.

The skill teaches an agent when to use the Actor, the two input keys it reads, live pricing, the 9-field row shape, the 20-row page cap, the difference between the `uksi` statutory instrument feed and the separate `ukpga` primary Acts feed, and how to filter, sort and cap returned rows locally. The bundled Python script uses only the standard library, validates limits, computes the charge cap, calls the Apify REST API, filters, sorts and dedupes rows, and can write them to a file.

## Install

```bash
npx skills add benthepythondev00/uk-legislation-scraper-skill --skill uk-legislation-scraper -y
```

Requires an Apify API token in `APIFY_TOKEN` for live runs. A dry run needs no token.

## Quick start

```bash
export APIFY_TOKEN=...
python3 skills/uk-legislation-scraper/scripts/query_uk_legislation.py \
  --query "data protection" --max-results 20
```

Preview the exact request and charge cap without spending:

```bash
python3 skills/uk-legislation-scraper/scripts/query_uk_legislation.py \
  --query "data protection" --max-results 20 --dry-run
```

Filter the returned rows locally after one paid call:

```bash
python3 skills/uk-legislation-scraper/scripts/query_uk_legislation.py \
  --query "data protection" --max-results 20 \
  --legislation-type UnitedKingdomStatutoryInstrument \
  --published-after 2025-01-01 --contains "act 2018" \
  --sort published-desc --top 5 --output rows.json
```

Local filters run after the Actor returns rows and do not lower its charge. The Actor has no type, date, summary or sort inputs, so use the bundled flags or narrow the `--query` when you need a smaller result set.

## What does a live run return?

On 2026-12-29 live runs on build `1.0.6` (`yEvzDQH6G8vB5NDTM`, Actor `HcJWiZrkcnlFMdnb2`) returned:

- Run `fEqdOCpoo95O56YJT` (dataset `j7wlnPXMpSm5M1e0w`, input `{"query":"environment","maxResults":3}`, cap `$0.007`): `SUCCEEDED` in about 4 seconds with 3 rows, charging `apify-actor-start: 1` and `apify-default-dataset-item: 3`. Row 3 (`uksi/2025/997`) has `summary: null` and `legislation_url` ending `/made`.
- Run `JA96X51jdBbbjXyWD` (dataset `vTE8TKd2C5Ga7KKFR`, input `{"query":"data protection","maxResults":20}`, cap `$0.041`): `SUCCEEDED` in about 3 seconds with 20 rows, charging `apify-actor-start: 1` and `apify-default-dataset-item: 20`. All 20 rows are `UnitedKingdomStatutoryInstrument`, all have a summary and a `/data.htm` link, and published dates span 2019 to 2026. This is the committed sample output.
- Run `zt3RfQPlVquvUbEzu` (dataset `aq0Kaw6b7SlblJAAK`, input `{"query":"zzzznotexist","maxResults":3}`, cap `$0.007`): `FAILED` with exit code 91 and 0 rows, charging `apify-actor-start: 1` and `apify-default-dataset-item: 0`. The log ended with `RuntimeError: legislation.gov.uk returned no matching records. Check the input filters and try again.`
- Run `BUCRjJtdCipy9Kv2X` (dataset `A0xwCFplIJx9PsNdW`, input `{"maxResults":3}`, cap `$0.00705`): the platform stored `{"maxResults":3,"query":"environment"}` and returned the same 3 environment rows, charging `apify-actor-start: 1` and `apify-default-dataset-item: 3`.

Every row has 9 keys: `identifier`, `title`, `summary`, `published_at`, `updated_at`, `legislation_type`, `legislation_url`, `source` and `scraped_at`.

What a run does and does not include:

- **Included:** UK statutory instruments (`uksi/...`) and Welsh statutory instruments (`wsi/...`) matched by title words, with publisher identifier, title, summary, timestamps and link.
- **Not included:** primary Acts from `/ukpga/data.csv`, other UK legislation types, full-text search of instrument bodies, PDF or XML link columns, or fields such as year, number, ISBN, author or subject.
- **Row cap:** the feed returns 20 rows per page and the Actor reads page 1 only. `maxResults` is 1 to 1000, default 3, and is applied as `rows[:maxResults]`; values above 20 cannot return more than 20 rows.
- **Page parameter:** the direct feed supports `&page=2`, `&page=3` and so on, but the Actor does not pass it. The committed 20-row sample is the complete page 1 for `data protection`.
- **Empty results:** zero matching rows fail the run with exit code 91, push no sentinel row and charge only the `$0.00005` start event.
- **WAF retries:** CloudFront can return HTTP 202 with `x-amzn-waf-action: challenge`; the Actor retries with curl TLS and up to five Apify Proxy routes. Live runs took 2.8 to 4.2 seconds on 2026-12-29, one run took 61.5 seconds on 2026-12-22.

## What is inside

| File | Contents |
| --- | --- |
| [skills/uk-legislation-scraper/SKILL.md](skills/uk-legislation-scraper/SKILL.md) | Skill instructions with YAML frontmatter (`name`, `description`, `license: MIT`), 9-field table, setup, live pricing, 8 verified limits and traps, CLI quick start, input table, workflow and attribution. |
| [skills/uk-legislation-scraper/scripts/query_uk_legislation.py](skills/uk-legislation-scraper/scripts/query_uk_legislation.py) | Standard-library CLI: validates the two inputs, estimates cost from the 20-row page cap, enforces `maxTotalChargeUsd`, calls the Apify REST API, filters locally, sorts, dedupes and supports `--top`, `--output` and `--dry-run`. |
| [skills/uk-legislation-scraper/references/actor-inputs.md](skills/uk-legislation-scraper/references/actor-inputs.md) | Input keys, schema and runtime defaults, request mapping, WAF retries, live pricing tiers, cost math, cap behavior and dated live runs. |
| [skills/uk-legislation-scraper/references/output-fields.md](skills/uk-legislation-scraper/references/output-fields.md) | All 9 fields, CSV column mapping, dropped columns, null rules and live sample statistics. |
| [skills/uk-legislation-scraper/references/legislation-gov-uk-feed.md](skills/uk-legislation-scraper/references/legislation-gov-uk-feed.md) | Feed columns, title matching, 20-row pages, uksi versus ukpga coverage, WAF notes, licence, monitoring recipe and related Actors. |
| [skills/uk-legislation-scraper/examples/input-sample.json](skills/uk-legislation-scraper/examples/input-sample.json) | The live sample input (`query` data protection, `maxResults` 20). |
| [skills/uk-legislation-scraper/examples/real-sample-output.json](skills/uk-legislation-scraper/examples/real-sample-output.json) | 20 live rows returned by run `JA96X51jdBbbjXyWD` on 2026-12-29. |
| [scripts/generate_snapshot.py](scripts/generate_snapshot.py) | Refreshes `data/actor.json` from the public Apify Store API and latest build definition, picks the effective pricing record and fails on drift with `--check`. |
| [schema.jsonld](schema.jsonld) | Schema.org `SoftwareSourceCode` metadata for this skill repository. |
| [tests/test_skill.py](tests/test_skill.py) | Offline checks for frontmatter, prose hygiene, documented traps, CLI validation, exact cost caps, local filters, sorting, dry-run CLI, request shape, snapshot contract, sample rows, JSON-LD, install docs and prohibited links. |

## Verify locally

```bash
python3 -m unittest discover -s tests -v
python3 scripts/generate_snapshot.py --check
```

The test suite is offline. `generate_snapshot.py --check` calls the public Apify Store API and the build endpoint, and confirms the committed metadata, effective pricing, input bounds, memory limits and build version still match the live Actor.

## Cost and limits

The Actor is pay per event effective `2026-07-18T23:05:19.000Z`. The public Store API and markdown twin list four plan tiers: `$0.002` per saved row and `$0.00005` per Actor Start on Free, `$0.0018` and `$0.000045` Bronze, `$0.0017` and `$0.0000425` Silver, and `$0.0016` and `$0.00004` Gold. The authenticated owner pricing record also declares Platinum (`$0.0015` per row, `$0.0000375` start) and Diamond (`$0.0014` per row, `$0.000035` start). The live Store markdown shows `from $1.60 / 1,000 results` (the Gold rate). Build `1.0.6` declares 512 to 1024 MB memory, so a run bills one start event.

Saved rows cannot exceed `min(maxResults, 20)`, so the Free-plan ceiling is `min(maxResults, 20) * $0.002 + $0.00005`: `$0.00605` for the default 3 rows, `$0.04005` for a 20-row query and `$0.04005` for `maxResults: 1000` because page 1 holds at most 20 rows. A zero-row run fails and costs `$0.00005` (start event only). State the estimate before the first run and keep a `maxTotalChargeUsd` cap. The bundled CLI computes the worst case and adds a `$0.001` buffer, so `--max-results 20` sends `maxTotalChargeUsd=0.04105`.

Behaviors worth knowing before you rely on a result:

- `query` defaults to `environment` when omitted; the Actor sends it as the feed `title` parameter. Title matching is word-based and case-insensitive, not a strict phrase search. An explicit empty string removes the `title` parameter in the Actor source.
- `maxResults` defaults to 3, clamps to 1 to 1000 and slices the feed rows. The feed page 1 holds at most 20 rows.
- The Actor reads `/uksi/data.csv` only. That feed contains `UnitedKingdomStatutoryInstrument` (`uksi/...`) and `WelshStatutoryInstrument` (`wsi/...`) rows. Primary Acts (`UnitedKingdomPublicGeneralAct`) come from `/ukpga/data.csv` and are not returned by the Actor.
- `summary` can be `null`; `legislation_url` uses the XHTML default view link when present and otherwise the `LINK` column ending `/made`.
- `scraped_at` is written per row and can differ within one run. All other fields come from the live publisher response.
- legislation.gov.uk is published by The National Archives. The Actor and this skill are independent and not affiliated with The National Archives or legislation.gov.uk. Rows are publisher metadata, not legal advice; verify provisions on the linked page and preserve Open Government Licence v3.0 attribution.

## Attribution and live product

Built and maintained by Ben ([benthepythondev on Apify](https://apify.com/benthepythondev)). Run the Actor, read live pricing, or connect it through Apify MCP:

- Actor page: https://apify.com/benthepythondev/uk-legislation-scraper
- Actor markdown twin: https://apify.com/benthepythondev/uk-legislation-scraper.md
- MCP endpoint: https://mcp.apify.com/?tools=benthepythondev/uk-legislation-scraper
- Apify Console API tokens: https://console.apify.com/account/integrations
- legislation.gov.uk data help: https://www.legislation.gov.uk/help/data
- Open Government Licence v3.0: https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/
- Related Apify Actors: [UK Parliament Bills Scraper](https://apify.com/benthepythondev/uk-parliament-bills-scraper), [UK Food Hygiene Scraper](https://apify.com/benthepythondev/uk-food-hygiene-scraper), [UK Police Crime Scraper](https://apify.com/benthepythondev/uk-police-crime-scraper), [UK Postcodes Scraper](https://apify.com/benthepythondev/uk-postcodes-scraper)

## License

MIT for the skill package and scripts. legislation.gov.uk content is published under the Open Government Licence v3.0 except where otherwise stated; preserve attribution to legislation.gov.uk and review the licence before redistributing records.
