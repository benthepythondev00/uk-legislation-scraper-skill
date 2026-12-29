"""Offline tests for the UK Legislation Scraper agent skill package."""
from __future__ import annotations

import argparse
import http.server
import json
import os
import re
import subprocess
import sys
import threading
import unittest
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "uk-legislation-scraper"
SKILL_MD = SKILL_DIR / "SKILL.md"
SCRIPT = SKILL_DIR / "scripts" / "query_uk_legislation.py"
ACTOR_URL = "https://apify.com/benthepythondev/uk-legislation-scraper"
MCP_URL = "https://mcp.apify.com/?tools=benthepythondev/uk-legislation-scraper"
LEGISLATION_HELP_URL = "https://www.legislation.gov.uk/help/data"
OGL_URL = "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"
SCHEMA_FIELDS = {
    "identifier", "title", "summary", "published_at", "updated_at",
    "legislation_type", "legislation_url", "source", "scraped_at",
}

sys.path.insert(0, str(SKILL_DIR / "scripts"))
sys.path.insert(0, str(ROOT / "scripts"))
import query_uk_legislation as q  # noqa: E402
import generate_snapshot as gs  # noqa: E402


class FrontmatterTests(unittest.TestCase):
    def setUp(self):
        self.text = SKILL_MD.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", self.text, re.S)
        self.assertIsNotNone(m, "SKILL.md must start with YAML frontmatter")
        self.meta = {}
        for line in m.group(1).splitlines():
            key, _, value = line.partition(":")
            self.meta[key.strip()] = value.strip()
        self.body = m.group(2)

    def test_name_format(self):
        self.assertEqual(self.meta.get("name"), "uk-legislation-scraper")
        self.assertRegex(self.meta["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(self.meta["name"]), 64)

    def test_description(self):
        desc = self.meta.get("description", "")
        self.assertTrue(20 <= len(desc) <= 1024, len(desc))
        self.assertNotIn(": ", desc)
        self.assertNotIn("\u2014", desc)
        self.assertNotIn("\u2013", desc)
        for word in (
            "UK", "statutory instruments", "legislation.gov.uk", "Apify",
            "maxResults", "20", "uksi", "wsi", "Acts", "CLI",
        ):
            self.assertIn(word, desc)

    def test_license(self):
        self.assertEqual(self.meta.get("license"), "MIT")
        self.assertIn("MIT License", (ROOT / "LICENSE").read_text(encoding="utf-8"))

    def test_progressive_disclosure(self):
        self.assertLess(len(self.text.splitlines()), 220)
        for link in (
            "references/actor-inputs.md",
            "references/output-fields.md",
            "references/legislation-gov-uk-feed.md",
            "examples/input-sample.json",
            "examples/real-sample-output.json",
        ):
            self.assertIn(link, self.body)

    def test_public_prose_hygiene(self):
        paths = [
            SKILL_MD, ROOT / "README.md", ROOT / "llms.txt", ROOT / "schema.jsonld",
            SKILL_DIR / "references" / "actor-inputs.md",
            SKILL_DIR / "references" / "output-fields.md",
            SKILL_DIR / "references" / "legislation-gov-uk-feed.md",
        ]
        for path in paths:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, f"em dash in {path.name}")
            self.assertNotIn("\u2013", text, f"en dash in {path.name}")
            low = text.lower()
            for bad in ("github.io", "stripe.com", "gumroad", "rapidapi",
                        "paypal.com", "api.market", "whop.com", "lemonsqueezy",
                        "paddle.com", "mcpize", "zyla", "apilayer", "apihub",
                        "listingrail"):
                self.assertNotIn(bad, low, f"{bad} in {path.name}")
            for invisible in ("\u200b", "\u200c", "\u200d", "\ufeff"):
                self.assertNotIn(invisible, text, f"invisible char in {path.name}")

    def test_attribution_and_cost(self):
        self.assertIn(ACTOR_URL, self.text)
        self.assertIn(MCP_URL, self.text)
        self.assertIn("0.002", self.text)
        self.assertIn("0.00005", self.text)
        self.assertIn("0.00605", self.text)
        self.assertIn("0.04005", self.text)
        self.assertIn("maxTotalChargeUsd", self.text)
        self.assertIn("2026-12-29", self.text)
        self.assertIn("1.0.6", self.text)
        self.assertIn("maxResults", self.text)
        self.assertIn("pay-per-event", self.text)
        self.assertIn("not affiliated with The National Archives", self.text)
        self.assertIn("legislation.gov.uk", self.text)
        self.assertIn("Open Government Licence", self.text)

    def test_documented_traps(self):
        refs = (SKILL_DIR / "references" / "actor-inputs.md").read_text(encoding="utf-8")
        notes = (SKILL_DIR / "references" / "legislation-gov-uk-feed.md").read_text(encoding="utf-8")
        out = (SKILL_DIR / "references" / "output-fields.md").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        combined = "\n".join((self.body, refs, notes, out, readme))
        for needle in (
            "fEqdOCpoo95O56YJT", "j7wlnPXMpSm5M1e0w", "JA96X51jdBbbjXyWD",
            "vTE8TKd2C5Ga7KKFR", "zt3RfQPlVquvUbEzu", "aq0Kaw6b7SlblJAAK",
            "BUCRjJtdCipy9Kv2X", "A0xwCFplIJx9PsNdW", "HcJWiZrkcnlFMdnb2",
            "yEvzDQH6G8vB5NDTM", "1.0.6", "page=2", "ukpga", "uksi", "wsi",
            "x-amzn-waf-action", "202", "0.04105", "0.00705", "0.04005",
            "0.00605", "0.002", "0.00005", "apify-actor-start",
            "apify-default-dataset-item", "zzzznotexist",
        ):
            self.assertIn(needle, combined, needle)
        for needle in ("maxResults", "query", "environment", "maxTotalChargeUsd",
                       "legislation_type", "legislation_url", "summary"):
            self.assertIn(needle, self.body, needle)
        self.assertIn("JA96X51jdBbbjXyWD", readme)
        self.assertIn("zt3RfQPlVquvUbEzu", readme)
        self.assertIn("1.0.6", readme)
        self.assertIn("UnitedKingdomStatutoryInstrument", out)
        self.assertIn("WelshStatutoryInstrument", out)
        self.assertIn("LEGISLATION", notes.upper())

    def test_output_field_table_covers_all_schema_fields(self):
        out = (SKILL_DIR / "references" / "output-fields.md").read_text(encoding="utf-8")
        self.assertEqual(len(SCHEMA_FIELDS), 9)
        for field in SCHEMA_FIELDS:
            self.assertIn(f"`{field}`", out, field)
            self.assertIn(f"`{field}`", self.body, field)


def make_args(**over):
    base = dict(
        query="environment", max_results=3, legislation_type=None, contains=None,
        published_after=None, published_before=None, has_summary=False,
        dedupe_by_id=False, sort="source", top=None, max_charge_usd=None,
        timeout=300, output=None, dry_run=False,
    )
    base.update(over)
    return argparse.Namespace(**base)


class ScriptTests(unittest.TestCase):
    def test_payload_and_validation(self):
        self.assertEqual(q.build_payload(make_args()),
                         {"query": "environment", "maxResults": 3})
        self.assertEqual(q.build_payload(make_args(query=" data protection ", max_results=20)),
                         {"query": "data protection", "maxResults": 20})
        self.assertEqual(q.build_payload(make_args(max_results=1)),
                         {"query": "environment", "maxResults": 1})
        self.assertEqual(q.build_payload(make_args(max_results=1000)),
                         {"query": "environment", "maxResults": 1000})
        for bad in (0, -1, 1001):
            with self.assertRaises(ValueError, msg=str(bad)):
                q.build_payload(make_args(max_results=bad))
        for bad_query in ("", "   "):
            with self.assertRaises(ValueError):
                q.build_payload(make_args(query=bad_query))

    def test_effective_rows(self):
        self.assertEqual(q.effective_rows({"query": "x", "maxResults": 1}), 1)
        self.assertEqual(q.effective_rows({"query": "x", "maxResults": 3}), 3)
        self.assertEqual(q.effective_rows({"query": "x", "maxResults": 20}), 20)
        self.assertEqual(q.effective_rows({"query": "x", "maxResults": 21}), 20)
        self.assertEqual(q.effective_rows({"query": "x", "maxResults": 1000}), 20)

    def test_cost_estimates_and_caps(self):
        one = q.build_payload(make_args(max_results=1))
        self.assertEqual(q.estimate_cost(one), 0.00205)
        self.assertEqual(q.cost_cap(one, None), 0.00305)

        three = q.build_payload(make_args(max_results=3))
        self.assertEqual(q.estimate_cost(three), 0.00605)
        self.assertEqual(q.cost_cap(three, None), 0.00705)

        twenty = q.build_payload(make_args(max_results=20))
        self.assertEqual(q.estimate_cost(twenty), 0.04005)
        self.assertEqual(q.cost_cap(twenty, None), 0.04105)

        maxed = q.build_payload(make_args(max_results=1000))
        self.assertEqual(q.estimate_cost(maxed), 0.04005)
        self.assertEqual(q.cost_cap(maxed, None), 0.04105)
        self.assertEqual(q.cost_cap(maxed, 0.02), 0.02)
        with self.assertRaises(ValueError):
            q.cost_cap(twenty, 0)
        with self.assertRaises(ValueError):
            q.cost_cap(twenty, -1)
        with self.assertRaises(ValueError):
            q.cost_cap(twenty, float("nan"))

    def test_dry_run_cli(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT),
             "--query", "data protection", "--max-results", "20", "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        out = json.loads(proc.stdout)
        sample = json.loads((SKILL_DIR / "examples" / "input-sample.json").read_text(encoding="utf-8"))
        self.assertTrue(out["dry_run"])
        self.assertEqual(out["actor"], "benthepythondev~uk-legislation-scraper")
        self.assertEqual(out["body"], sample)
        self.assertEqual(out["requested_max_results"], 20)
        self.assertEqual(out["feed_rows_per_page"], 20)
        self.assertEqual(out["max_billable_rows"], 20)
        self.assertEqual(out["memory_mbytes"], 512)
        self.assertEqual(out["start_events"], 1)
        self.assertEqual(out["estimated_cost_usd"], 0.04005)
        self.assertEqual(out["max_total_charge_usd"], 0.04105)
        self.assertEqual(out["cap_buffer_usd"], 0.001)
        self.assertEqual(out["local_filters"], {
            "legislation_type": None, "contains": None, "published_after": None,
            "published_before": None, "has_summary": False, "dedupe_by_id": False,
            "sort": "source", "top": None,
        })
        for needle in ("$0.002", "$0.00005", "maxResults", "uksi", "wsi", "20"):
            self.assertIn(needle, out["note"])
        self.assertNotIn("APIFY_TOKEN=", proc.stdout)

        proc = subprocess.run(
            [sys.executable, str(SCRIPT),
             "--query", "Data Protection", "--max-results", "1000",
             "--legislation-type", "UnitedKingdomStatutoryInstrument",
             "--contains", "act 2018", "--published-after", "2025-01-01",
             "--published-before", "2026-12-31", "--has-summary", "--dedupe-by-id",
             "--sort", "published-desc", "--top", "5", "--max-charge-usd", "0.02",
             "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        out = json.loads(proc.stdout)
        self.assertEqual(out["body"], {"query": "Data Protection", "maxResults": 1000})
        self.assertEqual(out["max_billable_rows"], 20)
        self.assertEqual(out["estimated_cost_usd"], 0.04005)
        self.assertEqual(out["max_total_charge_usd"], 0.02)
        self.assertEqual(out["cap_buffer_usd"], 0)
        self.assertEqual(out["local_filters"], {
            "legislation_type": "UnitedKingdomStatutoryInstrument",
            "contains": "act 2018",
            "published_after": "2025-01-01",
            "published_before": "2026-12-31",
            "has_summary": True,
            "dedupe_by_id": True,
            "sort": "published-desc",
            "top": 5,
        })

        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        out = json.loads(proc.stdout)
        self.assertEqual(out["body"], {"query": "environment", "maxResults": 3})
        self.assertEqual(out["max_billable_rows"], 3)
        self.assertEqual(out["estimated_cost_usd"], 0.00605)
        self.assertEqual(out["max_total_charge_usd"], 0.00705)

    def test_invalid_options_cli(self):
        cases = [
            (["--max-results", "0", "--dry-run"], "between 1 and 1000"),
            (["--max-results", "1001", "--dry-run"], "between 1 and 1000"),
            (["--query", "   ", "--dry-run"], "--query must not be empty"),
            (["--max-charge-usd", "0", "--dry-run"], "greater than 0"),
            (["--max-charge-usd", "-1", "--dry-run"], "greater than 0"),
            (["--timeout", "0", "--dry-run"], "--timeout must be at least 1"),
            (["--top", "0", "--dry-run"], "--top must be at least 1"),
            (["--contains", "   ", "--dry-run"], "--contains must not be empty"),
            (["--legislation-type", "  ", "--dry-run"], "--legislation-type must not be empty"),
            (["--published-after", "2025/01/01", "--dry-run"], "YYYY-MM-DD"),
            (["--published-after", "2025-02-30", "--dry-run"], "not a valid calendar date"),
            (["--published-after", "2026-01-01", "--published-before", "2025-01-01", "--dry-run"],
             "must not be later than"),
            (["--sort", "bogus", "--dry-run"], "invalid choice"),
        ]
        for extra, needle in cases:
            proc = subprocess.run(
                [sys.executable, str(SCRIPT)] + extra, capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 2, extra)
            self.assertIn(needle, proc.stderr, extra)

    def test_missing_token_exits_2(self):
        env = {k: v for k, v in os.environ.items() if k != "APIFY_TOKEN"}
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--query", "environment", "--max-results", "3"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("APIFY_TOKEN", proc.stderr)

    def test_local_filters_and_sorting(self):
        rows = json.loads(
            (SKILL_DIR / "examples" / "real-sample-output.json").read_text(encoding="utf-8")
        )
        default = q.local_filters(rows)
        self.assertEqual(len(default), 20)
        self.assertEqual(default[0]["identifier"], "http://www.legislation.gov.uk/id/uksi/2026/1291")
        self.assertEqual(default[-1]["identifier"], "http://www.legislation.gov.uk/id/uksi/2019/485")
        self.assertEqual(
            q.local_filters(rows, sort="published-desc")[0]["identifier"],
            "http://www.legislation.gov.uk/id/uksi/2026/1291",
        )
        self.assertEqual(
            q.local_filters(rows, sort="published-asc")[0]["identifier"],
            "http://www.legislation.gov.uk/id/uksi/2019/485",
        )
        self.assertEqual(
            q.local_filters(rows, sort="updated-desc")[0]["identifier"],
            "http://www.legislation.gov.uk/id/uksi/2026/1291",
        )
        self.assertEqual(
            q.local_filters(rows, sort="updated-asc")[0]["identifier"],
            "http://www.legislation.gov.uk/id/uksi/2022/1022",
        )
        self.assertEqual(
            q.local_filters(rows, sort="title")[0]["identifier"],
            "http://www.legislation.gov.uk/id/uksi/2025/1221",
        )
        self.assertEqual(
            [r["title"] for r in q.local_filters(rows, sort="title")],
            sorted((r["title"] for r in rows), key=str.casefold),
        )
        self.assertEqual(len(q.local_filters(rows, legislation_type="UnitedKingdomStatutoryInstrument")), 20)
        self.assertEqual(len(q.local_filters(rows, legislation_type="unitedkingdomstatutoryinstrument")), 20)
        self.assertEqual(len(q.local_filters(rows, legislation_type="WelshStatutoryInstrument")), 0)
        self.assertEqual(len(q.local_filters(rows, contains="act 2018")), 15)
        self.assertEqual(len(q.local_filters(rows, contains="DATA PROTECTION")), 18)
        self.assertEqual(len(q.local_filters(rows, contains="protection")), 20)
        self.assertEqual(len(q.local_filters(rows, published_after="2025-01-01")), 6)
        self.assertEqual(len(q.local_filters(rows, published_before="2020-01-01")), 3)
        self.assertEqual(len(q.local_filters(rows, published_after="2024-01-01")), 7)
        self.assertEqual(len(q.local_filters(rows, has_summary=True)), 20)
        self.assertEqual(len(q.local_filters(rows, dedupe_by_id=True)), 20)
        self.assertEqual(len(q.local_filters(rows, top=5)), 5)
        self.assertEqual(
            len(q.local_filters(rows, published_after="2025-01-01", contains="act 2018", top=2)),
            2,
        )

        synthetic = [
            {"identifier": "id-a", "title": "Environment Rules", "summary": "A summary",
             "published_at": "2026-01-02T00:00:00Z", "updated_at": "2026-01-03T00:00:00Z",
             "legislation_type": "UnitedKingdomStatutoryInstrument"},
            {"identifier": "id-b", "title": "Water Rules", "summary": None,
             "published_at": "2025-01-02T00:00:00Z", "updated_at": None,
             "legislation_type": "WelshStatutoryInstrument"},
            {"identifier": "id-c", "title": None, "summary": None,
             "published_at": None, "updated_at": "2026-01-01T00:00:00Z",
             "legislation_type": None},
            {"identifier": "id-a", "title": "Environment Rules", "summary": "A summary",
             "published_at": "2026-01-02T00:00:00Z", "updated_at": "2026-01-03T00:00:00Z",
             "legislation_type": "UnitedKingdomStatutoryInstrument"},
            "not a row",
            {"identifier": "", "title": ""},
        ]
        self.assertEqual(len(q.local_filters(synthetic)), 4)
        self.assertEqual(len(q.local_filters(synthetic, dedupe_by_id=True)), 3)
        self.assertEqual(len(q.local_filters(synthetic, legislation_type="WelshStatutoryInstrument")), 1)
        self.assertEqual(len(q.local_filters(synthetic, contains="environment")), 2)
        self.assertEqual(len(q.local_filters(synthetic, has_summary=True)), 2)
        self.assertEqual(len(q.local_filters(synthetic, published_after="2025-06-01")), 2)
        self.assertEqual(len(q.local_filters(synthetic, published_before="2025-06-01")), 1)
        self.assertEqual(q.local_filters(synthetic, sort="title")[-1]["identifier"], "id-c")
        self.assertEqual(
            [r["identifier"] for r in q.local_filters(synthetic, sort="published-asc")],
            ["id-b", "id-a", "id-a", "id-c"],
        )
        self.assertEqual(
            [r["identifier"] for r in q.local_filters(synthetic, sort="updated-asc")],
            ["id-c", "id-a", "id-a", "id-b"],
        )
        self.assertEqual(
            [r["identifier"] for r in q.local_filters(synthetic, sort="updated-desc")],
            ["id-a", "id-a", "id-c", "id-b"],
        )
        with self.assertRaises(ValueError):
            q.local_filters(synthetic, sort="bogus")
        with self.assertRaises(ValueError):
            q.local_filters(synthetic, contains=" ")
        with self.assertRaises(ValueError):
            q.local_filters(synthetic, top=0)
        with self.assertRaises(ValueError):
            q.local_filters(synthetic, published_after="2025-01-01", published_before="2024-01-01")

    def test_run_request_http_shape(self):
        seen = {}

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                return

            def do_POST(self):
                length = int(self.headers.get("Content-Length") or 0)
                seen["path"] = self.path
                seen["auth"] = self.headers.get("Authorization")
                seen["ua"] = self.headers.get("User-Agent")
                seen["probe"] = self.headers.get("X-IE-Probe")
                seen["body"] = json.loads(self.rfile.read(length).decode())
                body = json.dumps([{
                    "identifier": "http://www.legislation.gov.uk/id/uksi/2026/1291",
                    "title": "The Data Protection Act 2018 (Competent Authorities) Regulations 2026",
                    "summary": "These Regulations add the College of Policing.",
                    "published_at": "2026-12-09T03:05:58.899378Z",
                    "updated_at": "2026-12-28T00:10:00Z",
                    "legislation_type": "UnitedKingdomStatutoryInstrument",
                    "legislation_url": "http://www.legislation.gov.uk/uksi/2026/1291/made/data.htm",
                    "source": "legislation.gov.uk",
                    "scraped_at": "2026-12-29T21:05:27.455345+00:00",
                }]).encode()
                self.send_response(201)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            rows = q.run_request(
                {"query": "data protection", "maxResults": 20}, 0.04105, 30, "test-token",
                base=f"http://127.0.0.1:{server.server_address[1]}",
            )
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(rows[0]["identifier"], "http://www.legislation.gov.uk/id/uksi/2026/1291")
        parsed = urllib.parse.urlparse(seen["path"])
        query = urllib.parse.parse_qs(parsed.query)
        self.assertEqual(
            parsed.path,
            "/acts/benthepythondev~uk-legislation-scraper/run-sync-get-dataset-items",
        )
        self.assertEqual(query["timeout"], ["30"])
        self.assertEqual(query["maxTotalChargeUsd"], ["0.04105"])
        self.assertEqual(query["memory"], ["512"])
        self.assertEqual(seen["auth"], "Bearer test-token")
        self.assertEqual(seen["ua"], "uk-legislation-scraper-skill/1.0")
        self.assertEqual(seen["probe"], "1")
        self.assertEqual(seen["body"], {"query": "data protection", "maxResults": 20})

    def test_run_request_error_shape(self):
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                return

            def do_POST(self):
                length = int(self.headers.get("Content-Length") or 0)
                self.rfile.read(length)
                body = json.dumps({
                    "error": {
                        "type": "run-failed",
                        "message": "Actor run did not succeed (run ID: zt3RfQPlVquvUbEzu, status: FAILED).",
                    }
                }).encode()
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with self.assertRaises(RuntimeError) as ctx:
                q.run_request(
                    {"query": "zzzznotexist", "maxResults": 3}, 0.00705, 30, "test-token",
                    base=f"http://127.0.0.1:{server.server_address[1]}",
                )
        finally:
            server.shutdown()
            server.server_close()
        self.assertIn("HTTP 400", str(ctx.exception))
        self.assertIn("run-failed", str(ctx.exception))


class SnapshotTests(unittest.TestCase):
    def test_snapshot_contract(self):
        snap = json.loads((ROOT / "data" / "actor.json").read_text(encoding="utf-8"))
        self.assertEqual(snap["actor"], "benthepythondev/uk-legislation-scraper")
        self.assertEqual(snap["store_url"], ACTOR_URL)
        self.assertEqual(snap["actor_id"], "HcJWiZrkcnlFMdnb2")
        self.assertEqual(snap["name"], "uk-legislation-scraper")
        self.assertEqual(snap["mcp_url"], MCP_URL)
        self.assertEqual(snap["title"], "UK Legislation Scraper - Acts and Instruments")
        self.assertIn("Search UK legislation", snap["description"])
        self.assertTrue(snap["is_public"])
        self.assertTrue(snap["is_listed"])
        self.assertFalse(snap["is_deprecated"])
        self.assertEqual(snap["actor_permission_level"], "LIMITED_PERMISSIONS")
        self.assertEqual(snap["latest_build"]["build_number"], "1.0.6")
        self.assertEqual(snap["latest_build"]["build_id"], "yEvzDQH6G8vB5NDTM")
        self.assertTrue(snap["latest_build"]["finished_at"].startswith("2026-08-09"))
        self.assertEqual(snap["latest_build"]["min_memory_mbytes"], 512)
        self.assertEqual(snap["latest_build"]["max_memory_mbytes"], 1024)
        self.assertEqual(snap["pricing_model"], "PAY_PER_EVENT")
        self.assertTrue(snap["pricing_effective_since"].startswith("2026-07-18"))
        events = {e["event"]: e for e in snap["pricing_events"]}
        self.assertEqual([e["event"] for e in snap["pricing_events"]],
                         ["apify-actor-start", "apify-default-dataset-item"])
        self.assertEqual(events["apify-actor-start"]["price_usd"], 0.00005)
        self.assertEqual(events["apify-default-dataset-item"]["price_usd"], 0.002)
        self.assertEqual(events["apify-default-dataset-item"]["tier_prices_usd"],
                         {"FREE": 0.002, "BRONZE": 0.0018,
                          "SILVER": 0.0017, "GOLD": 0.0016})
        self.assertEqual(events["apify-actor-start"]["tier_prices_usd"],
                         {"FREE": 0.00005, "BRONZE": 0.000045,
                          "SILVER": 0.0000425, "GOLD": 0.00004})
        self.assertNotIn("PLATINUM", events["apify-default-dataset-item"]["tier_prices_usd"])
        self.assertEqual(snap["default_run_options"], {
            "build": "latest", "memory_mbytes": 512, "timeout_secs": 300,
        })
        self.assertEqual(snap["input_keys"], ["maxResults", "query"])
        self.assertEqual(snap["input_query"], {
            "type": "string", "default": "environment", "prefill": "environment",
        })
        self.assertEqual(snap["input_max_results"], {
            "type": "integer", "default": 3, "prefill": 3,
            "minimum": 1, "maximum": 1000,
        })
        self.assertEqual(snap["categories"], ["BUSINESS", "AUTOMATION", "OTHER"])

    def test_effective_pricing_picks_latest_started_entry(self):
        infos = [
            {"pricingModel": "PAY_PER_EVENT", "startedAt": "2026-07-16T21:29:48.800Z",
             "pricingPerEvent": {"actorChargeEvents": {
                 "apify-default-dataset-item": {"eventPriceUsd": 0.003},
             }}},
            {"pricingModel": "PAY_PER_EVENT", "startedAt": "2026-07-18T23:05:19.000Z",
             "pricingPerEvent": {"actorChargeEvents": {
                 "apify-default-dataset-item": {"eventTieredPricingUsd": {
                     "FREE": {"tieredEventPriceUsd": 0.002},
                     "GOLD": {"tieredEventPriceUsd": 0.0016}}},
             }}},
        ]
        info = gs.effective_pricing_info(infos)
        self.assertEqual(info["startedAt"], "2026-07-18T23:05:19.000Z")
        self.assertIsNone(gs.effective_pricing_info([]))
        self.assertEqual(gs.tier_prices({
            "eventTieredPricingUsd": {
                "FREE": {"tieredEventPriceUsd": 0.002},
                "PLATINUM": {"tieredEventPriceUsd": 0.0015},
                "DIAMOND": {"tieredEventPriceUsd": 0.0014},
            }
        }), {"FREE": 0.002, "PLATINUM": 0.0015, "DIAMOND": 0.0014})
        self.assertEqual(gs.tier_prices({"eventPriceUsd": 0.002}), {"FREE": 0.002})

    def test_parse_input_schema(self):
        keys, query, max_results = gs.parse_input_schema({
            "inputSchema": json.dumps({
                "properties": {
                    "query": {"type": "string", "default": "environment",
                              "prefill": "environment"},
                    "maxResults": {"type": "integer", "default": 3, "prefill": 3,
                                   "minimum": 1, "maximum": 1000},
                },
            }),
        })
        self.assertEqual(keys, ["maxResults", "query"])
        self.assertEqual(query["default"], "environment")
        self.assertEqual(max_results["maximum"], 1000)
        self.assertEqual(gs.parse_input_schema({"inputSchema": "not json"}), ([], None, None))

    def test_sample_output(self):
        rows = json.loads(
            (SKILL_DIR / "examples" / "real-sample-output.json").read_text(encoding="utf-8")
        )
        self.assertEqual(len(rows), 20)
        self.assertEqual(len({r["identifier"] for r in rows}), 20)
        self.assertEqual(rows[0]["identifier"], "http://www.legislation.gov.uk/id/uksi/2026/1291")
        self.assertEqual(
            rows[0]["title"],
            "The Data Protection Act 2018 (Competent Authorities) Regulations 2026",
        )
        self.assertEqual(
            rows[-1]["identifier"],
            "http://www.legislation.gov.uk/id/uksi/2019/485",
        )
        self.assertEqual(
            rows[-1]["title"],
            "The Data Protection, Privacy and Electronic Communications (Amendments etc) (EU Exit) (No. 2) Regulations 2019 (revoked)",
        )
        years = {y: sum(1 for r in rows if r["published_at"].startswith(str(y)))
                 for y in range(2019, 2027)}
        self.assertEqual(years, {2019: 3, 2020: 2, 2021: 0, 2022: 3,
                                 2023: 5, 2024: 1, 2025: 4, 2026: 2})
        self.assertEqual(min(r["published_at"] for r in rows),
                         "2019-03-08T11:35:22.096372Z")
        self.assertEqual(max(r["published_at"] for r in rows),
                         "2026-12-09T03:05:58.899378Z")
        self.assertEqual(min(r["updated_at"] for r in rows),
                         "2022-10-29T23:10:00Z")
        self.assertEqual(max(r["updated_at"] for r in rows),
                         "2026-12-28T00:10:00Z")
        self.assertEqual(sum(1 for r in rows if "data protection" in r["title"].lower()), 18)
        self.assertEqual(
            sum(1 for r in rows
                if "act 2018" in ((r["title"] or "") + " " + (r["summary"] or "")).lower()),
            15,
        )
        for row in rows:
            self.assertEqual(set(row.keys()), SCHEMA_FIELDS)
            self.assertEqual(row["source"], "legislation.gov.uk")
            self.assertEqual(row["legislation_type"], "UnitedKingdomStatutoryInstrument")
            self.assertTrue(row["summary"])
            self.assertTrue(row["identifier"].startswith(
                "http://www.legislation.gov.uk/id/uksi/"))
            self.assertTrue(row["legislation_url"].endswith("/data.htm"))
            self.assertRegex(row["scraped_at"],
                             r"^2026-12-29T21:05:\d{2}\.\d{6}\+00:00$")
        row_2022 = next(r for r in rows if r["identifier"].endswith("/uksi/2022/1022"))
        self.assertEqual(
            row_2022["title"],
            "The Protection of Freedoms Act 2012 (Destruction, Retention and Use of Biometric Data) (Transitional, Transitory and Saving Provisions) (Amendment) Order 2022",
        )

    def test_input_example(self):
        sample = json.loads(
            (SKILL_DIR / "examples" / "input-sample.json").read_text(encoding="utf-8")
        )
        self.assertEqual(sample, {"query": "data protection", "maxResults": 20})

    def test_schema_jsonld(self):
        data = json.loads((ROOT / "schema.jsonld").read_text(encoding="utf-8"))
        self.assertEqual(data["@context"], "https://schema.org")
        self.assertEqual(data["@type"], "SoftwareSourceCode")
        self.assertEqual(
            data["codeRepository"],
            "https://github.com/benthepythondev00/uk-legislation-scraper-skill",
        )
        self.assertEqual(data["isBasedOn"]["url"], ACTOR_URL)
        self.assertEqual(data["isBasedOn"]["@type"], "SoftwareApplication")
        self.assertEqual(data["author"]["url"], "https://apify.com/benthepythondev")
        self.assertEqual(data["license"], "https://opensource.org/licenses/MIT")
        self.assertEqual(data["datePublished"], "2026-12-29")
        self.assertEqual(data["dateModified"], "2026-12-29")
        self.assertNotIn(data["@type"], ("HowTo", "FAQPage", "SpecialAnnouncement"))

    def test_docs_install_and_links(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        for text in (readme, llms):
            self.assertIn(
                "npx skills add benthepythondev00/uk-legislation-scraper-skill", text
            )
            self.assertIn(ACTOR_URL, text)
            self.assertIn(MCP_URL, text)
        self.assertIn("fEqdOCpoo95O56YJT", readme)
        self.assertIn("JA96X51jdBbbjXyWD", readme)
        self.assertIn("zt3RfQPlVquvUbEzu", readme)
        self.assertIn("BUCRjJtdCipy9Kv2X", readme)
        self.assertIn("0.04005", readme)
        self.assertIn(LEGISLATION_HELP_URL, readme)
        self.assertIn(OGL_URL, readme)
        self.assertIn("data/actor.json", readme)
        for actor in ("uk-parliament-bills-scraper", "uk-food-hygiene-scraper",
                      "uk-police-crime-scraper", "uk-postcodes-scraper"):
            self.assertIn(f"https://apify.com/benthepythondev/{actor}", readme)
        self.assertIn(
            "https://raw.githubusercontent.com/benthepythondev00/"
            "uk-legislation-scraper-skill/main/skills/uk-legislation-scraper/SKILL.md",
            llms,
        )

    def test_no_prohibited_links_in_bundle(self):
        bad = ("github.io", "stripe.com", "gumroad.com", "rapidapi.com", "paypal.com",
               "api.market", "whop.com", "lemonsqueezy", "paddle.com", "mcpize",
               "zyla", "apilayer", "apihub", "listingrail")
        for path in ROOT.rglob("*"):
            if (not path.is_file() or "tests" in path.parts or "examples" in path.parts
                    or path.suffix == ".pyc" or path.name == ".gitignore"
                    or "__pycache__" in path.parts):
                continue
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
            for needle in bad:
                self.assertNotIn(needle, text, f"{needle} in {path.relative_to(ROOT)}")

    def test_all_json_files_parse(self):
        for path in ROOT.rglob("*.json"):
            if "__pycache__" in path.parts:
                continue
            json.loads(path.read_text(encoding="utf-8"))
        json.loads((ROOT / "schema.jsonld").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
