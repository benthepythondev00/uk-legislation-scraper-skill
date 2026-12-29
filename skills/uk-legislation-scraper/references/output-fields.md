# Output fields

Every record returned by the [UK Legislation Scraper Actor](https://apify.com/benthepythondev/uk-legislation-scraper) is a flat JSON object with 9 keys. There is no nested object and there is no sentinel row; a query with zero matches fails the run and leaves the dataset empty.

## Field table

| Field | Type | Source CSV column | Meaning |
| --- | --- | --- | --- |
| `identifier` | string | `ID` | Full legislation URI, e.g. `http://www.legislation.gov.uk/id/uksi/2026/1291` |
| `title` | string | `TITLE` | Instrument title, matched against the `query` words |
| `summary` | string or null | `SUMMARY` | Publisher summary text; empty or whitespace-only values become `null` |
| `published_at` | string or null | `PUBLISHED` | Publication timestamp as published, e.g. `2026-12-09T03:05:58.899378Z` |
| `updated_at` | string or null | `UPDATED` | Last update timestamp as published, e.g. `2026-12-28T00:10:00Z` |
| `legislation_type` | string or null | `DocumentMainType` | Document type, observed values `UnitedKingdomStatutoryInstrument` and `WelshStatutoryInstrument` |
| `legislation_url` | string or null | `LINK (Website (XHTML) Default View)` or fallback `LINK` | Default view URL when the XHTML column is present, otherwise the feed `LINK` value (`.../made`) |
| `source` | string | not in CSV | Constant `legislation.gov.uk` |
| `scraped_at` | string | not in CSV | ISO 8601 UTC timestamp written by the Actor for each row, e.g. `2026-12-29T21:05:27.455345+00:00` |

HTML entities and tags are cleaned with lxml and whitespace is collapsed by the Actor's `clean()` helper. Empty strings become `null`; no field is guessed when the publisher leaves it blank.

## What the Actor drops

The feed CSV exposes more columns than the 9 Actor fields. The Actor maps only `ID`, `TITLE`, `SUMMARY`, `PUBLISHED`, `UPDATED`, `DocumentMainType` and the two link columns above. It drops the remaining link formats (`LINK (SELF)`, `LINK`, `LINK (XML)`, `LINK (XML - Cymru)`, `LINK (RDF/XML)`, `LINK (RDF/XML - Cymru)`, `LINK (AKN)`, `LINK (AKN - Cymru)`, `LINK (HTML snippet)`, `LINK (HTML snippet - Cymru)`, `LINK (HTML5 snippet - Cymru)`, `LINK (Website (XHTML) Default View - Cymru)`, `LINK (PDF)`, `LINK (PDF - Cymru)`, `LINK (Table of Contents)`, `LINK (Table of Contents - Cymru)` where present) and the metadata columns `AUTHOR`, `YEAR`, `NUMBER`, `ISBN`, `AlternativeNumber`, `CreationDate`, `SUBJECT`, `CATEGORY` and `Supersedes` where present. Query the direct CSV feed when you need year, number, PDF links or ISBN.

The CSV header changes with the request. A probe with `title=environment` returned 32 columns including the Cymru link variants and a trailing empty column; a probe with no `title` returned 25 columns. All columns mapped by the Actor were present in both shapes.

## Live sample statistics

The committed 20-row sample comes from run `JA96X51jdBbbjXyWD` (dataset `vTE8TKd2C5Ga7KKFR`, input `{"query":"data protection","maxResults":20}`, 2026-12-29):

- All 20 rows have `legislation_type` `UnitedKingdomStatutoryInstrument`; 0 rows were `WelshStatutoryInstrument` for this query.
- All 20 have a non-empty `summary` and a `legislation_url` ending in `/data.htm`.
- All 20 `identifier` values are unique and start with `http://www.legislation.gov.uk/id/uksi/`.
- `published_at` ranges from `2019-03-08T11:35:22.096372Z` (`uksi/2019/485`) to `2026-12-09T03:05:58.899378Z` (`uksi/2026/1291`).
- `updated_at` ranges from `2022-10-29T23:10:00Z` (`uksi/2022/1022`) to `2026-12-28T00:10:00Z` (`uksi/2026/1291`).
- 18 of 20 titles contain the exact phrase "data protection"; 2 contain the words separately, including `uksi/2022/1022` ("The Protection of Freedoms Act 2012 ... Biometric Data)").
- 15 of 20 rows contain "act 2018" somewhere in title or summary.
- Published rows by year: 2019 (3), 2020 (2), 2021 (0), 2022 (3), 2023 (5), 2024 (1), 2025 (4), 2026 (2).

The default 3-row environment run `fEqdOCpoo95O56YJT` (dataset `j7wlnPXMpSm5M1e0w`) also shows the null and fallback paths:

| Row | `identifier` | `title` | `summary` | `legislation_url` |
| --- | --- | --- | --- | --- |
| 1 | `.../id/uksi/2026/492` | The Environment Act 2021 (Commencement No. 11) Regulations 2026 | present | `.../uksi/2026/492/made/data.htm` |
| 2 | `.../id/uksi/2025/1073` | The Noise Emission in the Environment by Equipment for Use Outdoors (Amendment and Transitional) Regulations 2025 | present | `.../uksi/2025/1073/made/data.htm` |
| 3 | `.../id/uksi/2025/997` | The Environment Agency (Holme Styes Reservoir) Drought (No. 2) Order 2025 | `null` | `.../uksi/2025/997/made` |

## Sample row

Row 1 of the committed 20-row sample:

```json
{
  "identifier": "http://www.legislation.gov.uk/id/uksi/2026/1291",
  "title": "The Data Protection Act 2018 (Competent Authorities) Regulations 2026",
  "summary": "These Regulations add the College of Policing to the list of competent authorities in Schedule 7 to the Data Protection Act 2018 (c. 12) (\u201cthe 2018 Act\u201d).",
  "published_at": "2026-12-09T03:05:58.899378Z",
  "updated_at": "2026-12-28T00:10:00Z",
  "legislation_type": "UnitedKingdomStatutoryInstrument",
  "legislation_url": "http://www.legislation.gov.uk/uksi/2026/1291/made/data.htm",
  "source": "legislation.gov.uk",
  "scraped_at": "2026-12-29T21:05:27.455345+00:00"
}
```

`scraped_at` changes on every run. All other fields come from the publisher response; `identifier` is a full URI and `legislation_url` redirects from HTTP to HTTPS when fetched.

## Null and edge rules

- `summary` is `null` when the CSV value is empty or whitespace. In the environment query on 2026-12-29, 2 of 20 feed rows had a blank summary.
- `legislation_url` uses the XHTML default view column first and falls back to `LINK`; both forms answered HTTP 200 on 2026-12-29.
- `published_at` and `updated_at` are passed through as the publisher wrote them. Do not assume a fixed sub-second precision or timezone suffix; parse as ISO 8601 and compare the first 10 characters for date bounds.
- `legislation_type` comes from `DocumentMainType`; `WelshStatutoryInstrument` rows use IDs with a `wsi/` prefix inside the same `uksi/data.csv` feed.
- Zero rows never produce a dataset item. The run fails with exit code 91 and an empty dataset.
