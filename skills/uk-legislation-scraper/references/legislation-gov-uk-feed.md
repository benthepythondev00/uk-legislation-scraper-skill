# legislation.gov.uk feed notes

The [UK Legislation Scraper Actor](https://apify.com/benthepythondev/uk-legislation-scraper) reads the public CSV feed at `https://www.legislation.gov.uk/uksi/data.csv`. This reference records the upstream behavior observed on 2026-12-29, the scope limits an agent should know before quoting the data, and the official pages to cite.

## Endpoint and observed response

- **Base feed:** `https://www.legislation.gov.uk/uksi/data.csv?title=<query>`
- **Method and headers:** `GET` with a descriptive `User-Agent`, `Accept` and `Accept-Language: en-US,en;q=0.9`. No login, API key or cookie is required.
- **Content type:** `text/csv;charset=utf-8` with a UTF-8 BOM on the first header cell.
- **Row size:** every observed successful response held at most 20 rows. `title=environment` returned 20 rows (29,437 bytes), `title=data protection` returned 20 rows (27,019 bytes), `title=the environment agency` returned 17 rows (21,786 bytes), `title=amendment` returned 20 rows, `title=environment act` returned 20 rows and `title=zzzznotexist` returned 0 rows (1 byte).
- **Scope:** the feed covers UK statutory instruments (`uksi/...`) and Welsh statutory instruments (`wsi/...`). Observed `DocumentMainType` values were `UnitedKingdomStatutoryInstrument` and `WelshStatutoryInstrument`.

## Title query behavior

- `title` is matched against instrument titles, case-insensitively. `title=ENVIRONMENT` returned the same 20 rows as `title=environment`.
- Multi-word queries match words rather than a strict phrase. `title=data protection` returned 18 of 20 rows containing the exact phrase "data protection" and 2 rows containing both words separately, for example `uksi/2022/1022` ("The Protection of Freedoms Act 2012 (Destruction, Retention and Use of Biometric Data) ...").
- `summary` is not searched; only the title is matched.
- With no `title` parameter, the feed returned the newest first page: 20 rows starting at `uksi/2026/1380` (The Mid Yorkshire Hospitals ... (Amendment) Order 2026). An empty `title=` behaved the same way.
- An unknown word returns HTTP 200 with a one-byte CSV containing no data rows.

## Pagination and the 20-row page cap

The feed returns 20 rows per page and honors a `page` query parameter:

| Request on 2026-12-29 | Rows | First ID | Last ID |
| --- | --- | --- | --- |
| `uksi/data.csv?title=environment` | 20 | `uksi/2026/492` | `uksi/2023/381` |
| `uksi/data.csv?title=environment&page=1` | 20 | `uksi/2026/492` | `uksi/2023/381` |
| `uksi/data.csv?title=environment&page=2` | 20 | `uksi/2023/341` | `uksi/2019/1350` |
| `uksi/data.csv?title=environment&page=3` | 20 | `uksi/2019/1313` | `wsi/2017/633` |

`pageSize=5` and `perPage=5` did not change the page size; both returned 20 rows. The Actor never sends `page`, so it always reads page 1 and `maxResults` above 20 cannot return additional rows. To collect every match, call the direct feed with `page=1`, `page=2` and so on until a short or empty page, or use narrower title queries.

## Acts and other legislation types

The Actor title says "Acts and Instruments", but the Actor only calls `/uksi/data.csv`. Primary Acts live on a different feed:

- `https://www.legislation.gov.uk/ukpga/data.csv?title=environment` returned HTTP 200 with 6 rows, including Environment Act 2021 (2021), Natural Environment and Rural Communities Act 2006 (2006) and Clean Neighbourhoods and Environment Act 2005 (2005), all with `DocumentMainType` `UnitedKingdomPublicGeneralAct`.
- Scottish instruments, Northern Ireland rules, Church Measures and EU-derived legislation use their own feed prefixes on legislation.gov.uk and are not read by the Actor.

If a task requires primary Acts, call the `ukpga` feed directly or pick a different tool. Do not tell a user the Actor returned "Acts" when the rows all have `legislation_type: UnitedKingdomStatutoryInstrument` or `WelshStatutoryInstrument`.

## CloudFront WAF challenge and retries

On 2026-12-29 plain HTTP clients started receiving `HTTP 202` with `Content-Length: 0` and the header `x-amzn-waf-action: challenge` from `https://www.legislation.gov.uk/` after a burst of probes. A browser TLS impersonation request (`curl_cffi` with Chrome fingerprints) returned HTTP 200 for the CSV feed and the help pages. The Actor handles this path by retrying once through `curl_cffi` and then up to five rotating Apify Proxy URLs. Live runs on 2026-12-29 succeeded in 2.8 to 4.2 seconds; run `8jBVaMyWBoC8fTZhb` on 2026-12-22 took 61.5 seconds, so allow the default 300 second timeout.

The earlier failed run `zt3RfQPlVquvUbEzu` (`zzzznotexist`) reached the feed successfully and failed on zero matching rows, not on the WAF challenge.

## Official pages, licence and attribution

- legislation.gov.uk data and help page: https://www.legislation.gov.uk/help/data (HTTP 200 on 2026-12-29)
- Open Government Licence v3.0: https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/ (HTTP 200 on 2026-12-29)
- Publisher site footer: content is available under the Open Government Licence v3.0 except where otherwise stated; the site also contains content derived from EUR-Lex under Commission Decision 2011/833/EU.
- legislation.gov.uk is published by The National Archives. The Actor and this skill are independent and not affiliated with The National Archives or legislation.gov.uk. Source names describe compatibility only.
- Preserve the canonical `identifier` or `legislation_url` when quoting a row. Summaries are publisher text, not legal advice; verify consequential decisions on the linked page or with a qualified professional.

## Monitoring recipe

1. Save an Apify Task with a short query and `maxResults: 20`.
2. Run it on a schedule and keep `identifier` as the stable key.
3. Compare the current rows with the previous run on `identifier`, `updated_at` and `legislation_type`.
4. Treat a 20-row page as possibly truncated and add narrower queries or page the direct feed.
5. Log failed runs separately: a zero-row query costs `$0.00005` and leaves the dataset empty, so a later empty dataset does not mean the feed changed.

## Related Apify Actors

- [UK Parliament Bills Scraper](https://apify.com/benthepythondev/uk-parliament-bills-scraper)
- [UK Food Hygiene Scraper](https://apify.com/benthepythondev/uk-food-hygiene-scraper)
- [UK Police Crime Scraper](https://apify.com/benthepythondev/uk-police-crime-scraper)
- [UK Postcodes Scraper](https://apify.com/benthepythondev/uk-postcodes-scraper)
