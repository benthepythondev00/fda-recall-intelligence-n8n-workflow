#!/usr/bin/env python3
"""Offline tests for the n8n workflow, GitHub Action runner and published bundle."""
from __future__ import annotations

import csv
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORKFLOW_PATH = ROOT / "workflows" / "fda-recall-monitor.json"
ACTOR_URL = "https://apify.com/benthepythondev/fda-recall-intelligence"
RUNNER_PATH = ROOT / "scripts" / "run_fda_recalls.py"
PROHIBITED = (
    "github.io", "stripe.com", "gumroad.com", "rapidapi.com",
    "paypal.com", "lemonsqueezy", "apify_api_", "listingrail",
)


def load_runner():
    spec = importlib.util.spec_from_file_location("run_fda_recalls", RUNNER_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


class WorkflowBundleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow = json.loads(WORKFLOW_PATH.read_text(encoding="utf-8"))
        cls.nodes = {node["name"]: node for node in cls.workflow["nodes"]}
        cls.runner = load_runner()

    def test_workflow_shape(self):
        self.assertEqual(self.workflow["name"], "Send daily FDA recall alerts to Slack and Sheets")
        self.assertFalse(self.workflow["active"])
        self.assertEqual(self.workflow["settings"]["executionOrder"], "v1")
        expected = {
            "Daily schedule",
            "Set watch settings",
            "Run FDA Recall Intelligence",
            "Filter new recalls and build digest",
            "Send Slack digest",
            "Split recall rows",
            "Append to Google Sheets",
        }
        self.assertTrue(expected.issubset(self.nodes))
        self.assertEqual(self.workflow["connections"]["Daily schedule"]["main"][0][0]["node"], "Set watch settings")
        self.assertEqual(self.workflow["connections"]["Set watch settings"]["main"][0][0]["node"], "Run FDA Recall Intelligence")
        self.assertEqual(
            self.workflow["connections"]["Run FDA Recall Intelligence"]["main"][0][0]["node"],
            "Filter new recalls and build digest",
        )
        targets = [row["node"] for row in self.workflow["connections"]["Filter new recalls and build digest"]["main"][0]]
        self.assertEqual(targets, ["Send Slack digest", "Split recall rows"])
        self.assertEqual(
            self.workflow["connections"]["Split recall rows"]["main"][0][0]["node"],
            "Append to Google Sheets",
        )

    def test_notes_and_no_embedded_credentials(self):
        notes = [node for node in self.workflow["nodes"] if node["type"] == "n8n-nodes-base.stickyNote"]
        self.assertGreaterEqual(len(notes), 4)
        all_text = json.dumps(self.workflow)
        self.assertIn(ACTOR_URL, all_text)
        self.assertNotIn('"credentials"', all_text)
        self.assertNotIn("apify_api_", all_text)
        self.assertIn("Authorization: Bearer YOUR_APIFY_TOKEN", all_text)
        for node in self.workflow["nodes"]:
            self.assertIn("position", node)
            self.assertIn("typeVersion", node)

    def test_set_node_matches_actor_inputs(self):
        assignments = {
            row["name"]: row
            for row in self.nodes["Set watch settings"]["parameters"]["assignments"]["assignments"]
        }
        expected = {
            "productType": "string",
            "classification": "string",
            "keywords": "string",
            "firmName": "string",
            "lookbackDays": "number",
            "maxResults": "number",
            "includeIntelligenceScore": "boolean",
            "minIntelligenceScore": "number",
            "dedupeDays": "number",
            "slackWebhookUrl": "string",
        }
        for name, value_type in expected.items():
            self.assertIn(name, assignments)
            self.assertEqual(assignments[name]["type"], value_type)

    def test_http_node_maps_inputs_to_actor(self):
        params = self.nodes["Run FDA Recall Intelligence"]["parameters"]
        self.assertEqual(
            params["url"],
            "https://api.apify.com/v2/acts/benthepythondev~fda-recall-intelligence/run-sync-get-dataset-items",
        )
        self.assertEqual(params["method"], "POST")
        self.assertEqual(params["authentication"], "genericCredentialType")
        self.assertEqual(params["genericAuthType"], "httpHeaderAuth")
        body = params["body"]
        self.assertTrue(body.startswith("={{ JSON.stringify("))
        for field in (
            "productType", "classification", "keywords", "firmName", "dateFrom",
            "dateTo", "maxResults", "includeIntelligenceScore",
        ):
            self.assertIn(field, body)

    def test_code_node_harness(self):
        proc = subprocess.run(
            ["node", str(ROOT / "tests" / "workflow_code_harness.mjs")],
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
        self.assertIn("all checks passed", proc.stdout)

    def test_runner_build_input(self):
        payload = self.runner.build_input(
            product_type="food",
            classification="class i, Class II",
            keywords="salmonella, listeria",
            firm_name="Example Firm",
            lookback_days=60,
            max_results=15,
            include_intelligence_score=True,
            today="2026-12-17",
        )
        self.assertEqual(
            payload,
            {
                "productType": "food",
                "classification": ["Class I", "Class II"],
                "keywords": ["salmonella", "listeria"],
                "firmName": "Example Firm",
                "dateFrom": "2026-10-18",
                "dateTo": "2026-12-17",
                "maxResults": 15,
                "includeIntelligenceScore": True,
            },
        )
        no_dates = self.runner.build_input(lookback_days=0, max_results=5, include_intelligence_score=False, today="2026-12-17")
        self.assertNotIn("dateFrom", no_dates)
        self.assertNotIn("dateTo", no_dates)
        self.assertFalse(no_dates["includeIntelligenceScore"])
        self.assertEqual(no_dates["productType"], "all")
        for bad in (
            {"product_type": "chemical"},
            {"classification": ",".join(f"Class {i}" for i in range(11))},
            {"keywords": "x" * 101},
            {"firm_name": "x" * 201},
            {"lookback_days": -1},
            {"lookback_days": 3651},
            {"lookback_days": "abc"},
            {"max_results": 0},
            {"max_results": 1001},
            {"max_results": "abc"},
            {"today": "17-12-2026"},
        ):
            with self.assertRaises(ValueError):
                self.runner.build_input(**bad)

    def test_runner_parse_filters_and_sorting(self):
        raw = json.loads((ROOT / "examples" / "raw-run.json").read_text(encoding="utf-8"))
        rows = self.runner.parse_rows(
            raw,
            classification=["Class I"],
            date_from="2026-10-18",
            date_to="2026-12-17",
        )
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[0]["recall_number"], "H-0230-2027")
        self.assertEqual(rows[0]["intelligence_score"], 95)
        self.assertEqual(rows[0]["recall_date"], "2026-11-13")
        self.assertEqual(rows[0]["source"], "fda-recall-intelligence")
        self.assertEqual(rows[0]["recall_key"], "H-0230-2027")
        self.assertEqual(len(self.runner.parse_rows(raw, min_intelligence_score=90)), 1)
        self.assertEqual(self.runner.parse_rows(raw, classification=["Class II"]), [])
        self.assertEqual(self.runner.parse_rows(raw, date_from="2026-12-01", date_to="2026-12-17"), [])
        wrapped = self.runner.parse_rows({"data": [raw[0], {"status": "no_results"}, {"product_description": ""}]})
        self.assertEqual(len(wrapped), 1)
        fallback = self.runner.parse_rows([{**raw[0], "recall_number": "", "event_id": "evt-1"}])
        self.assertTrue(fallback[0]["recall_key"].startswith("evt-1:"))
        self.assertEqual(self.runner.parse_rows([]), [])
        self.assertEqual(self.runner.parse_rows(None), [])

    def test_runner_apply_seen(self):
        recalls = [{"recall_key": "A"}, {"recall_key": "B"}]
        fresh, state = self.runner.apply_seen(recalls, {}, dedupe_days=30, only_new=True, now=1000.0)
        self.assertEqual([row["recall_key"] for row in fresh], ["A", "B"])
        self.assertEqual(set(state), {"A", "B"})
        fresh2, state2 = self.runner.apply_seen(
            recalls, {**state, "old": 1000.0 - 40 * 86400}, dedupe_days=30, only_new=True, now=2000.0
        )
        self.assertEqual(fresh2, [])
        self.assertNotIn("old", state2)
        same, unchanged = self.runner.apply_seen(recalls, {}, dedupe_days=30, only_new=False, now=1000.0)
        self.assertEqual(len(same), 2)
        self.assertEqual(unchanged, {})

    def test_runner_format_digest(self):
        rows = json.loads((ROOT / "examples" / "real-run.json").read_text(encoding="utf-8"))
        recalls = self.runner.parse_rows(rows, date_from="2026-10-18", date_to="2026-12-17")
        self.assertEqual(len(recalls), 5)
        digest = self.runner.format_digest(recalls)
        self.assertIn("FDA recalls: 5 new recalls", digest)
        self.assertIn("[Class I | score 95] BioQuad LLC | H-0230-2027", digest)
        self.assertIn("Aroma Joe's Sausage Cheddar", digest)
        self.assertIn("Distribution: One distributor in VA", digest)
        self.assertIn("Distribution: Product was distributed to 415 domestic customer nationwide", digest)
        self.assertIn(ACTOR_URL, digest)
        self.assertIn("FDA recalls: 1 new recall", self.runner.format_digest([recalls[0]]))
        self.assertIn("FDA recalls: 0 new recalls", self.runner.format_digest([]))

    def test_cli_dry_run(self):
        proc = subprocess.run(
            [
                sys.executable, str(RUNNER_PATH), "--dry-run",
                "--product-type", "drug",
                "--classification", "Class I, Class II",
                "--keywords", "insulin, pacemaker",
                "--firm-name", "Pfizer",
                "--lookback-days", "14",
                "--max-results", "10",
                "--min-intelligence-score", "60",
                "--today", "2026-12-17",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(
            data["input"],
            {
                "productType": "drug",
                "classification": ["Class I", "Class II"],
                "keywords": ["insulin", "pacemaker"],
                "firmName": "Pfizer",
                "dateFrom": "2026-12-03",
                "dateTo": "2026-12-17",
                "maxResults": 10,
                "includeIntelligenceScore": True,
            },
        )
        self.assertEqual(data["filters"]["minIntelligenceScore"], 60)
        self.assertEqual(data["filters"]["dedupeDays"], 30)
        self.assertFalse(data["filters"]["onlyNew"])
        bad = subprocess.run(
            [sys.executable, str(RUNNER_PATH), "--dry-run", "--exclude-intelligence-score", "--min-intelligence-score", "50"],
            cwd=ROOT, text=True, capture_output=True, timeout=60,
        )
        self.assertEqual(bad.returncode, 2)
        self.assertIn("min_intelligence_score requires include_intelligence_score", bad.stderr)

    def _serve(self, handler_cls):
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        return server

    def test_cli_against_mock_apify_endpoint_with_state(self):
        captured = {}
        rows = json.loads((ROOT / "examples" / "raw-run.json").read_text(encoding="utf-8"))

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                captured["path"] = self.path
                captured["auth"] = self.headers.get("Authorization")
                captured["probe"] = self.headers.get("X-IE-Probe")
                captured["body"] = json.loads(self.rfile.read(length).decode("utf-8"))
                payload = json.dumps(rows).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *args):
                pass

        server = self._serve(Handler)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                out_path = pathlib.Path(tmp) / "fda-recalls.json"
                csv_path = pathlib.Path(tmp) / "fda-recalls.csv"
                state_path = pathlib.Path(tmp) / "fda-recalls-seen.json"
                gh_path = pathlib.Path(tmp) / "github-output.txt"
                env = {k: v for k, v in os.environ.items() if not k.startswith("FDA_RECALL_") and k != "APIFY_TOKEN"}
                args = [
                    sys.executable, str(RUNNER_PATH),
                    "--token", "test-token",
                    "--endpoint", f"http://127.0.0.1:{server.server_port}/run-sync-get-dataset-items",
                    "--product-type", "food",
                    "--classification", "Class I",
                    "--lookback-days", "60",
                    "--max-results", "5",
                    "--today", "2026-12-17",
                    "--min-intelligence-score", "80",
                    "--only-new",
                    "--state-path", str(state_path),
                    "--output", str(out_path),
                    "--csv-output", str(csv_path),
                    "--github-output", str(gh_path),
                    "--probe",
                ]
                proc = subprocess.run(args, cwd=ROOT, text=True, capture_output=True, timeout=60, env=env)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(captured["auth"], "Bearer test-token")
                self.assertEqual(captured["probe"], "1")
                self.assertIn("timeout=300", captured["path"])
                self.assertIn("format=json", captured["path"])
                self.assertEqual(
                    captured["body"],
                    {
                        "productType": "food",
                        "classification": ["Class I"],
                        "keywords": [],
                        "firmName": "",
                        "dateFrom": "2026-10-18",
                        "dateTo": "2026-12-17",
                        "maxResults": 5,
                        "includeIntelligenceScore": True,
                    },
                )
                written = json.loads(out_path.read_text(encoding="utf-8"))
                self.assertEqual(len(written), 5)
                self.assertEqual(written[0]["recall_number"], "H-0230-2027")
                with csv_path.open(encoding="utf-8", newline="") as handle:
                    csv_rows = list(csv.DictReader(handle))
                self.assertEqual(len(csv_rows), 5)
                self.assertEqual(csv_rows[0]["recall_number"], "H-0230-2027")
                self.assertEqual(csv_rows[0]["classification"], "Class I")
                self.assertEqual(csv_rows[0]["recall_date"], "2026-11-13")
                gh_text = gh_path.read_text(encoding="utf-8")
                self.assertIn("count=5", gh_text)
                self.assertIn("output_path=", gh_text)
                self.assertIn("csv_path=", gh_text)
                self.assertIn("FDA_RECALL_EOF", gh_text)
                state = json.loads(state_path.read_text(encoding="utf-8"))
                self.assertEqual(len(state), 5)
                # Second run with the same state file returns no new recalls.
                second = subprocess.run(args, cwd=ROOT, text=True, capture_output=True, timeout=60, env=env)
                self.assertEqual(second.returncode, 0, second.stderr)
                self.assertEqual(json.loads(out_path.read_text(encoding="utf-8")), [])
                self.assertIn("FDA recalls: 0 new recalls", second.stdout)
        finally:
            server.shutdown()
            server.server_close()

    def test_cli_reports_http_failure(self):
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                payload = b'{"error":{"message":"actor failed"}}'
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *args):
                pass

        server = self._serve(Handler)
        try:
            proc = subprocess.run(
                [
                    sys.executable, str(RUNNER_PATH),
                    "--token", "test-token",
                    "--endpoint", f"http://127.0.0.1:{server.server_port}/run-sync-get-dataset-items",
                ],
                cwd=ROOT, text=True, capture_output=True, timeout=60,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertIn("HTTP 500", proc.stderr)
        finally:
            server.shutdown()
            server.server_close()

    def test_committed_real_run_and_snapshot(self):
        raw = json.loads((ROOT / "examples" / "raw-run.json").read_text(encoding="utf-8"))
        self.assertEqual(len(raw), 5)
        required_raw = {
            "product_type", "product_description", "classification", "status", "recalling_firm",
            "recall_number", "recall_initiation_date", "report_date", "distribution_pattern",
            "event_id", "intelligence_score",
        }
        for row in raw:
            self.assertTrue(required_raw.issubset(row), required_raw - set(row))
            self.assertEqual(row["classification"], "Class I")
            self.assertNotEqual(row.get("status"), "no_results")
        rows = json.loads((ROOT / "examples" / "real-run.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 5)
        required = set(self.runner.CSV_FIELDS)
        for row in rows:
            self.assertTrue(required.issubset(row), required - set(row))
            self.assertEqual(row["classification"], "Class I")
            self.assertEqual(row["source"], "fda-recall-intelligence")
            self.assertNotEqual(row.get("status"), "no_results")
        numbers = {row["recall_number"] for row in rows}
        self.assertIn("H-0230-2027", numbers)
        self.assertIn("H-0247-2027", numbers)
        input_data = json.loads((ROOT / "examples" / "input-real-run.json").read_text(encoding="utf-8"))
        self.assertEqual(
            input_data,
            {
                "productType": "food",
                "classification": ["Class I"],
                "keywords": [],
                "firmName": "",
                "dateFrom": "2026-10-18",
                "dateTo": "2026-12-17",
                "maxResults": 5,
                "includeIntelligenceScore": True,
            },
        )
        snapshot = json.loads((ROOT / "data" / "actor.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot["actor"], "benthepythondev/fda-recall-intelligence")
        self.assertEqual(snapshot["actor_id"], "txon0totUhxy0WIQ1")
        self.assertEqual(snapshot["store_url"], ACTOR_URL)
        self.assertEqual(snapshot["pricing_model"], "PAY_PER_EVENT")
        prices = {event["event"]: event["price_usd"] for event in snapshot["pricing_events"]}
        self.assertEqual(prices["apify-actor-start"], 0.00005)
        self.assertEqual(prices["apify-default-dataset-item"], 0.05)
        tiers = {event["event"]: event["tiers_usd"] for event in snapshot["pricing_events"]}
        self.assertEqual(tiers["apify-default-dataset-item"]["FREE"], 0.05)
        self.assertEqual(tiers["apify-default-dataset-item"]["GOLD"], 0.04)

    def test_docs_and_metadata(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("n8n", readme)
        self.assertIn(ACTOR_URL, readme)
        self.assertIn("Import from File", readme)
        self.assertIn("Authorization: Bearer", readme)
        self.assertIn("GitHub Action", readme)
        self.assertIn("FAQ", readme)
        self.assertNotIn("OPENAI_API_KEY", readme)
        self.assertNotIn("ANTHROPIC_API_KEY", readme)
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("n8n", llms)
        self.assertIn(ACTOR_URL, llms)
        action = (ROOT / "action.yml").read_text(encoding="utf-8")
        for needle in ("using: composite", "apify_token", "github.action_path", "output_path", "csv_path", "min_intelligence_score"):
            self.assertIn(needle, action)
        listing = (ROOT / "docs" / "listing-research.md").read_text(encoding="utf-8")
        for heading in (
            "# Listing research:", "## Search terms", "## Rivals", "## Applied",
            "## Feature baseline", "## AI search", "## Rank after live",
        ):
            self.assertIn(heading, listing)
        launch = (ROOT / "docs" / "launch-plan.md").read_text(encoding="utf-8")
        for heading in ("# Launch week:", "## Day 1", "## Day 2-3", "## Day 4-7", "## Measure"):
            self.assertIn(heading, launch)
        for path in ROOT.rglob("*"):
            if not path.is_file() or ".git" in path.parts or "tests" in path.parts:
                continue
            if "__pycache__" in path.parts:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for bad in PROHIBITED:
                self.assertNotIn(bad, text.lower(), f"{bad} in {path.relative_to(ROOT)}")
            if path.suffix != ".json":
                self.assertNotIn("\u2014", text, f"em dash in {path.relative_to(ROOT)}")
                self.assertNotIn("\u2013", text, f"en dash in {path.relative_to(ROOT)}")


if __name__ == "__main__":
    unittest.main()
