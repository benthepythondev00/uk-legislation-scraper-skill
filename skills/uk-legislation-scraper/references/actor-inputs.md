# Actor inputs

The [UK Legislation Scraper Actor](https://apify.com/benthepythondev/uk-legislation-scraper) (`benthepythondev/uk-legislation-scraper`, Actor id `HcJWiZrkcnlFMdnb2`) reads 2 optional keys. Bounds and defaults below come from live build `1.0.6` (`yEvzDQH6G8vB5NDTM`, finished 2026-08-09), the live Store API record and the Actor source in the `api_selling` checkout, checked on 2026-12-29.

| Key | Type | Default | Live bounds and behavior |
| --- | --- | --- | --- |
| `query` | string | `environment` in schema and live runs | Trimmed words searched in legislation titles. Sent as the feed `title` query parameter. An explicit empty string removes the parameter in the Actor source; the field has no length or character limit. |
| `maxResults` | integer | `3` in schema and runtime when omitted or 0 | 1 to 1000. Applied as `rows[:max_results]` after parsing. The feed page 1 holds at most 20 rows, so values above 20 cannot save more than 20 rows. |

There are no other input keys. Year, number, document type, date range, sort order and page are not Actor inputs. Unknown keys are ignored.

## Runtime defaults and clamping

- **Schema:** `query` default `environment`, prefill `environment`, type `string`, editor `textfield`. `maxResults` default 3, prefill 3, type `integer`, editor `number`, minimum 1, maximum 1000. The schema lists no required keys (`required: []`).
- **Observed platform default:** a live API run with input `{"maxResults": 3}` stored `{"maxResults": 3, "query": "environment"}` and returned the same 3 environment rows as the explicit default. That run was `BUCRjJtdCipy9Kv2X` (dataset `A0xwCFplIJx9PsNdW`, 2026-12-29T21:08:41Z). Pass `query` explicitly in scripts so intent is visible.
- **Source clamping:** `max_results = max(1, min(1000, int(inp.get("maxResults") or 3)))`. Omitting `maxResults`, passing `null` or passing 0 falls back to 3; negative values clamp to 1; values above 1000 clamp to 1000.
- **Blank query:** because `params` drops values equal to `None` or `""`, an explicit `"query": ""` produces a request without the `title` parameter. A direct probe of `https://www.legislation.gov.uk/uksi/data.csv` with no `title` returned 20 rows starting with SI `2026/1380` (The Mid Yorkshire Hospitals ... (Amendment) Order 2026), not environment matches. Pass a non-empty query when you want filtered results.

## Request mapping

1. The Actor calls `GET https://www.legislation.gov.uk/uksi/data.csv` with query parameter `title=<query>`, `User-Agent: benthepythondev Apify Actor/1.0 (+https://apify.com/benthepythondev)`, `Accept: application/json, application/xml, text/xml, text/plain;q=0.9, */*;q=0.8`, `Accept-Language: en-US,en;q=0.9`, a 90 second timeout and redirects followed. This direct `httpx` attempt runs once (`attempts=1`).
2. If that attempt returns no usable HTTP 200 response with a body (for example the CloudFront WAF `202` challenge), the Actor retries once through `curl_cffi` with `User-Agent: curl/8.7.1` and `accept: */*`, still with a 90 second timeout.
3. If the direct curl TLS request also fails, the Actor creates an Apify Proxy configuration and tries up to 5 rotating proxy URLs through `curl_cffi`.
4. If all routes fail, the run raises `legislation.gov.uk did not return a usable response after retries.` after the start event is billed.
5. The CSV response is parsed with `csv.DictReader`. Rows are kept when `identifier` or `title` is non-empty, each mapped row receives `source` and `scraped_at`, rows are cut to `rows[:max_results]`, and each row is pushed to the default dataset.
6. If zero rows remain, no sentinel row is pushed. The run raises `legislation.gov.uk returned no matching records. Check the input filters and try again.` and ends `FAILED`.
7. The run has `LIMITED_PERMISSIONS` with only `datasets.write`. It needs no legislation.gov.uk login, API key or cookie.

## Live runs on 2026-12-29

All four runs used build `1.0.6` (`yEvzDQH6G8vB5NDTM`) at 512 MB memory. Platform usage cost is Apify compute usage; actor charges are the per-event amounts below.

| Run | Input | Cap | Status and rows | Charged events | Usage and duration |
| --- | --- | --- | --- | --- | --- |
| `fEqdOCpoo95O56YJT` (dataset `j7wlnPXMpSm5M1e0w`) | `{"query":"environment","maxResults":3}` | `$0.007` | `SUCCEEDED`, 3 rows | start 1, result 3 | `$0.00018303`, 4.2s |
| `JA96X51jdBbbjXyWD` (dataset `vTE8TKd2C5Ga7KKFR`) | `{"query":"data protection","maxResults":20}` | `$0.041` | `SUCCEEDED`, 20 rows | start 1, result 20 | `$0.00024201`, 3.2s |
| `zt3RfQPlVquvUbEzu` (dataset `aq0Kaw6b7SlblJAAK`) | `{"query":"zzzznotexist","maxResults":3}` | `$0.007` | `FAILED`, exit 91, 0 rows | start 1, result 0 | `$0.00012188`, 2.5s |
| `BUCRjJtdCipy9Kv2X` (dataset `A0xwCFplIJx9PsNdW`) | `{"maxResults":3}` (stored as `{"maxResults":3,"query":"environment"}`) | `$0.00705` | `SUCCEEDED`, 3 rows | start 1, result 3 | `$0.00012260`, 2.0s |

The failed run log ended with `RuntimeError: legislation.gov.uk returned no matching records. Check the input filters and try again.` and exit code 91. Its dataset was empty (`[]`).

Earlier public runs on build `1.0.6` include `JV6PkLDV2T327LqFK` (2026-12-22, 3 rows), `8jBVaMyWBoC8fTZhb` (2026-12-22, 3 rows, 61.5 seconds, showing that WAF retries can extend runtime), `ZnRM9pwwe9bMF00C7` (2026-12-19, 1 row) and `lcOeQKkcXZQTkg7Wo` (2026-12-18, 1 row). Store stats on 2026-12-29 before the verification runs were 135 total runs, 2 total users, 1 user in the last 30 days and 29 public runs in the last 30 days with 29 `SUCCEEDED`, 0 `FAILED`, 0 `ABORTED` and 0 `TIMED-OUT`.

## Cost math and charge cap

Live pricing is `PAY_PER_EVENT`, effective `2026-07-18T23:05:19.000Z`. Both events use tiered plan pricing. The public Store API and markdown twin list four tiers (Free through Gold); the authenticated owner pricing record and checked-in `actor_pricing.json` additionally declare Platinum and Diamond rates:

| Plan | `apify-default-dataset-item` (result) | `apify-actor-start` |
| --- | --- | --- |
| Free | `$0.002` | `$0.00005` |
| Bronze | `$0.0018` | `$0.000045` |
| Silver | `$0.0017` | `$0.0000425` |
| Gold | `$0.0016` | `$0.00004` |
| Platinum | `$0.0015` | `$0.0000375` |
| Diamond | `$0.0014` | `$0.000035` |

The Store markdown twin shows `from $1.60 / 1,000 results` (the Gold rate). The start event is charged once per GB of Actor memory with a minimum of one event. Build `1.0.6` declares `minMemoryMbytes: 512` and `maxMemoryMbytes: 1024`, so a run at 512 or 1024 MB bills one start event. The public `pricingInfos` response used by `generate_snapshot.py` lists the four public tiers; the owner-authenticated actor record lists all six.

Saved rows cannot exceed `min(maxResults, 20)`, so the Free-plan ceiling is `min(maxResults, 20) * $0.002 + $0.00005`:

- `maxResults: 3` costs at most `$0.00605`; the bundled CLI sets `maxTotalChargeUsd=0.00705` with its `$0.001` buffer.
- `maxResults: 20` costs at most `$0.04005`; the CLI sets `maxTotalChargeUsd=0.04105`.
- `maxResults: 1000` still returns at most 20 rows, so the worst case is `$0.04005` and the CLI sets `maxTotalChargeUsd=0.04105`.
- A zero-row run charges one start event (`$0.00005`) and zero result events.

`maxTotalChargeUsd` belongs in the URL query string of `run-sync-get-dataset-items`, never in the JSON body. An explicit `--max-charge-usd` overrides the computed cap and omits the buffer.

## Local filters and script behavior

The Actor has no filter or sort inputs beyond `query` and `maxResults`. The bundled `query_uk_legislation.py` reads `APIFY_TOKEN` from the environment only, sends `memory=512`, computes the cap, and applies these filters after the paid call:

- `--legislation-type` exact case-insensitive match on `legislation_type`, such as `UnitedKingdomStatutoryInstrument` or `WelshStatutoryInstrument`.
- `--contains` case-insensitive substring over `title` and `summary`.
- `--published-after` and `--published-before` inclusive `YYYY-MM-DD` bounds on the first 10 characters of `published_at`.
- `--has-summary` keeps rows with a non-empty summary.
- `--dedupe-by-id` drops duplicate non-empty `identifier` values.
- `--sort source|published-desc|published-asc|updated-desc|updated-asc|title`, default `source` preserving feed order.
- `--top` cuts the filtered, sorted rows; `--output` writes JSON to a file.

Local filters cannot recover rows the Actor did not fetch. To see more than 20 matches, page the direct feed or run several narrower title queries.
