#!/usr/bin/env python3
"""Run the UK Legislation Scraper Apify Actor and filter its rows locally.

Standard library only. The Actor queries the public legislation.gov.uk CSV feed
(`uksi/data.csv?title=...`) and returns one flat JSON row per UK or Welsh
statutory instrument. Use --dry-run to see the exact request and charge cap
without making a paid call. Local filters and --output run after the Actor
returns rows and do not add cost.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

ACTOR = "benthepythondev~uk-legislation-scraper"
API_BASE = "https://api.apify.com/v2"
# Live pricing checked 2026-12-29: PAY_PER_EVENT since 2026-07-18 with the
# Apify Free plan at $0.002 per saved row and $0.00005 per Actor Start event.
# The start event is charged once per GB of Actor memory (minimum one) and
# build 1.0.6 allows 512 to 1024 MB, so a run bills one start event.
# shortcut: fixed Free-plan rates and the observed 20-row feed page cap, refresh when the live pricing or feed changes.
PRICE_PER_RESULT_USD = 0.002
START_PRICE_USD = 0.00005
CAP_BUFFER_USD = 0.001
MIN_RESULTS = 1
MAX_RESULTS_LIMIT = 1000
DEFAULT_MAX_RESULTS = 3
DEFAULT_QUERY = "environment"
FEED_ROWS_PER_PAGE = 20
MEMORY_MBYTES = 512
START_EVENTS = 1
SORT_OPTIONS = (
    "source",
    "published-desc",
    "published-asc",
    "updated-desc",
    "updated-asc",
    "title",
)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def build_payload(args: argparse.Namespace) -> dict:
    query = str(args.query or "").strip()
    if not query:
        raise ValueError("--query must not be empty")
    if not MIN_RESULTS <= args.max_results <= MAX_RESULTS_LIMIT:
        raise ValueError(
            f"--max-results must be between {MIN_RESULTS} and {MAX_RESULTS_LIMIT}; "
            "the Actor input schema accepts 1 to 1000 and clamps out-of-range values"
        )
    return {"query": query, "maxResults": int(args.max_results)}


def effective_rows(payload: dict) -> int:
    # The uksi/wsi CSV feed holds 20 rows per page and the Actor only reads page 1.
    return min(int(payload["maxResults"]), FEED_ROWS_PER_PAGE)


def estimate_cost(payload: dict) -> float:
    estimate = effective_rows(payload) * PRICE_PER_RESULT_USD
    estimate += START_EVENTS * START_PRICE_USD
    return round(estimate, 5)


def cost_cap(payload: dict, max_charge_usd: float | None) -> float:
    if max_charge_usd is not None:
        if not math.isfinite(max_charge_usd) or max_charge_usd <= 0:
            raise ValueError("--max-charge-usd must be greater than 0")
        return round(max_charge_usd, 5)
    return round(estimate_cost(payload) + CAP_BUFFER_USD, 5)


def parse_date_bound(value: str | None, label: str) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not DATE_RE.fullmatch(text):
        raise ValueError(f"{label} must use YYYY-MM-DD")
    try:
        datetime.strptime(text, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError(f"{label} is not a valid calendar date: {text}") from exc
    return text


def is_legislation_row(row) -> bool:
    if not isinstance(row, dict):
        return False
    return bool(str(row.get("identifier") or "").strip()
                or str(row.get("title") or "").strip())


def local_filters(
    rows: list,
    legislation_type: str | None = None,
    contains: str | None = None,
    published_after: str | None = None,
    published_before: str | None = None,
    has_summary: bool = False,
    dedupe_by_id: bool = False,
    sort: str = "source",
    top: int | None = None,
) -> list:
    if sort not in SORT_OPTIONS:
        raise ValueError(f"sort must be one of: {', '.join(SORT_OPTIONS)}")
    type_filter = None
    if legislation_type is not None:
        type_filter = str(legislation_type).strip().casefold()
        if not type_filter:
            raise ValueError("--legislation-type must not be empty")
    needle = None
    if contains is not None:
        needle = str(contains).strip().casefold()
        if not needle:
            raise ValueError("--contains must not be empty")
    after = parse_date_bound(published_after, "--published-after")
    before = parse_date_bound(published_before, "--published-before")
    if after and before and after > before:
        raise ValueError("--published-after must not be later than --published-before")
    if top is not None and top < 1:
        raise ValueError("--top must be at least 1")

    kept = []
    seen_ids: set[str] = set()
    for row in rows:
        if not is_legislation_row(row):
            continue
        if type_filter is not None:
            row_type = str(row.get("legislation_type") or "").strip().casefold()
            if row_type != type_filter:
                continue
        if needle is not None:
            haystack = " ".join(
                str(row.get(key) or "") for key in ("title", "summary")
            ).casefold()
            if needle not in haystack:
                continue
        if after is not None:
            published = str(row.get("published_at") or "").strip()
            if not published or published[:10] < after:
                continue
        if before is not None:
            published = str(row.get("published_at") or "").strip()
            if not published or published[:10] > before:
                continue
        if has_summary and not str(row.get("summary") or "").strip():
            continue
        if dedupe_by_id:
            identifier = str(row.get("identifier") or "").strip()
            if identifier:
                if identifier in seen_ids:
                    continue
                seen_ids.add(identifier)
        kept.append(row)

    if sort == "title":
        kept.sort(key=lambda row: str(row.get("identifier") or ""))
        kept.sort(key=lambda row: (
            not bool(row.get("title")),
            str(row.get("title") or "").casefold(),
        ))
    elif sort in ("published-desc", "published-asc", "updated-desc", "updated-asc"):
        field = "published_at" if sort.startswith("published") else "updated_at"
        kept.sort(key=lambda row: str(row.get("identifier") or ""))
        if sort.endswith("-desc"):
            kept.sort(key=lambda row: str(row.get(field) or ""), reverse=True)
        else:
            kept.sort(key=lambda row: (
                not bool(row.get(field)),
                str(row.get(field) or ""),
            ))
    if top is not None:
        kept = kept[:top]
    return kept


def run_request(
    payload: dict,
    cap: float,
    timeout: int,
    token: str,
    base: str = API_BASE,
) -> list:
    query = urllib.parse.urlencode({
        "timeout": timeout,
        "maxTotalChargeUsd": cap,
        "memory": MEMORY_MBYTES,
    })
    url = f"{base}/acts/{ACTOR}/run-sync-get-dataset-items?{query}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "uk-legislation-scraper-skill/1.0",
            "X-IE-Probe": "1",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout + 30) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:600]
        raise RuntimeError(f"Apify API HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Apify API request failed: {exc.reason}") from exc
    data = json.loads(body) if body.strip() else []
    if not isinstance(data, list):
        raise RuntimeError(f"unexpected Apify response: {body[:400]}")
    return data


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description=(
            "Run the UK Legislation Scraper Apify Actor and print the returned "
            "UK statutory instrument rows as JSON."
        ),
        epilog=(
            "Cost checked live 2026-12-29: pay per event since 2026-07-18. On "
            "the Apify Free plan each saved row costs $0.002 and each Actor "
            "Start event costs $0.00005; build 1.0.6 allows 512 to 1024 MB, "
            "so a run at 512 MB bills one start event. The Actor reads page 1 "
            "of the uksi and wsi CSV feed, which holds at most 20 rows, slices "
            "rows[:maxResults] and fails with zero rows after charging the "
            "start event. Local filters run after the paid call and do not "
            "add cost."
        ),
    )
    p.add_argument("--query", default=DEFAULT_QUERY,
                   help="Words searched in legislation titles (default environment).")
    p.add_argument("--max-results", type=int, default=DEFAULT_MAX_RESULTS,
                   help="Maximum rows requested (1-1000, default 3; page 1 holds at most 20 rows).")
    p.add_argument("--legislation-type", default=None,
                   help="Local filter: keep rows whose legislation_type matches, e.g. UnitedKingdomStatutoryInstrument.")
    p.add_argument("--contains", default=None,
                   help="Local filter: case-insensitive substring in title or summary.")
    p.add_argument("--published-after", default=None,
                   help="Local filter: keep rows published on or after YYYY-MM-DD.")
    p.add_argument("--published-before", default=None,
                   help="Local filter: keep rows published on or before YYYY-MM-DD.")
    p.add_argument("--has-summary", action="store_true",
                   help="Local filter: keep rows with a non-empty summary.")
    p.add_argument("--dedupe-by-id", action="store_true",
                   help="Drop duplicate rows that share the same identifier.")
    p.add_argument("--sort", choices=SORT_OPTIONS, default="source",
                   help="Order of returned rows after local filters (default source order).")
    p.add_argument("--top", type=int, default=None,
                   help="Return at most this many rows after sorting.")
    p.add_argument("--max-charge-usd", type=float, default=None,
                   help="Explicit maxTotalChargeUsd cap; overrides the computed cap.")
    p.add_argument("--timeout", type=int, default=300,
                   help="Apify run timeout in seconds (default 300).")
    p.add_argument("--output", default=None,
                   help="Write the filtered JSON rows to this file instead of stdout.")
    p.add_argument("--dry-run", action="store_true",
                   help="Print the request, cost estimate and cap without making a call.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])
    try:
        payload = build_payload(args)
        if args.timeout < 1:
            raise ValueError("--timeout must be at least 1")
        estimate = estimate_cost(payload)
        cap = cost_cap(payload, args.max_charge_usd)
        buffer_usd = 0 if args.max_charge_usd is not None else CAP_BUFFER_USD
        local_filters(
            [],
            legislation_type=args.legislation_type,
            contains=args.contains,
            published_after=args.published_after,
            published_before=args.published_before,
            has_summary=args.has_summary,
            dedupe_by_id=args.dedupe_by_id,
            sort=args.sort,
            top=args.top,
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    filters = {
        "legislation_type": args.legislation_type,
        "contains": args.contains,
        "published_after": args.published_after,
        "published_before": args.published_before,
        "has_summary": bool(args.has_summary),
        "dedupe_by_id": bool(args.dedupe_by_id),
        "sort": args.sort,
        "top": args.top,
    }
    if args.dry_run:
        out = {
            "dry_run": True,
            "actor": ACTOR,
            "body": payload,
            "requested_max_results": payload["maxResults"],
            "feed_rows_per_page": FEED_ROWS_PER_PAGE,
            "max_billable_rows": effective_rows(payload),
            "memory_mbytes": MEMORY_MBYTES,
            "start_events": START_EVENTS,
            "estimated_cost_usd": estimate,
            "max_total_charge_usd": cap,
            "cap_buffer_usd": buffer_usd,
            "local_filters": filters,
            "note": (
                "$0.002 per saved row plus $0.00005 per start event on the Free plan; "
                "the Actor reads page 1 of the uksi and wsi CSV feed (at most 20 rows), "
                "slices rows[:maxResults] and fails with zero rows after charging the "
                "start event; maxResults above 20 cannot return more rows; local filters "
                "do not reduce the charge."
            ),
        }
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0
    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token:
        print("error: set APIFY_TOKEN", file=sys.stderr)
        return 2
    try:
        raw_rows = run_request(payload, cap, args.timeout, token)
        rows = local_filters(
            raw_rows,
            legislation_type=args.legislation_type,
            contains=args.contains,
            published_after=args.published_after,
            published_before=args.published_before,
            has_summary=args.has_summary,
            dedupe_by_id=args.dedupe_by_id,
            sort=args.sort,
            top=args.top,
        )
    except (ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    text = json.dumps(rows, indent=2, ensure_ascii=False)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
        print(f"Wrote {len(rows)} rows to {args.output}", file=sys.stderr)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
