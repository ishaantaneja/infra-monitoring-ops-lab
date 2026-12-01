"""Validate shipped Compose, Prometheus, Grafana and document files."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
EM_DASH = "\u2014"
EN_DASH = "\u2013"


def repo_text_files() -> list[Path]:
    skip_dirs = {".git", "__pycache__", "output", ".venv", "venv"}
    skip_suffixes = {".pyc", ".png", ".jpg", ".jpeg", ".gif", ".webp"}
    files = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in skip_dirs for part in path.parts):
            continue
        if path.suffix.lower() in skip_suffixes:
            continue
        files.append(path)
    return files


class ComposeAndPrometheusTests(unittest.TestCase):
    def test_compose_pins_expected_images(self) -> None:
        compose = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
        services = compose["services"]
        self.assertEqual(services["prometheus"]["image"], "prom/prometheus:v3.16.0")
        self.assertEqual(services["node-exporter"]["image"], "prom/node-exporter:v1.13.1")
        self.assertEqual(services["grafana"]["image"], "grafana/grafana:13.3.2")
        self.assertIn("--config.file=/etc/prometheus/prometheus.yml", services["prometheus"]["command"])
        self.assertIn("--storage.tsdb.path=/prometheus", services["prometheus"]["command"])
        self.assertIn("--path.rootfs=/host", services["node-exporter"]["command"])
        self.assertEqual(services["node-exporter"]["pid"], "host")
        self.assertIn("/:/host:ro,rslave", services["node-exporter"]["volumes"])
        for service in services.values():
            for binding in service.get("ports", []):
                self.assertTrue(
                    str(binding).startswith("127.0.0.1:"),
                    f"port binding should be localhost-only, got {binding}",
                )

    def test_prometheus_config_scrapes_lab_targets(self) -> None:
        config = yaml.safe_load((ROOT / "prometheus" / "prometheus.yml").read_text(encoding="utf-8"))
        self.assertEqual(config["global"]["scrape_interval"], "15s")
        self.assertEqual(config["rule_files"], ["alerts.yml"])
        jobs = {item["job_name"]: item for item in config["scrape_configs"]}
        self.assertIn("prometheus", jobs)
        self.assertIn("node", jobs)
        prom_targets = jobs["prometheus"]["static_configs"][0]["targets"]
        node_targets = jobs["node"]["static_configs"][0]["targets"]
        self.assertEqual(prom_targets, ["localhost:9090"])
        self.assertEqual(node_targets, ["node-exporter:9100"])

    def test_alert_rules_use_official_metrics_and_lab_thresholds(self) -> None:
        rules = yaml.safe_load((ROOT / "prometheus" / "alerts.yml").read_text(encoding="utf-8"))
        alerts = {item["alert"]: item for item in rules["groups"][0]["rules"]}
        self.assertEqual(
            set(alerts),
            {"InstanceDown", "HighCPU", "HighMemory", "DiskSpaceLow"},
        )
        self.assertEqual(alerts["InstanceDown"]["expr"].strip(), "up == 0")
        self.assertIn("node_cpu_seconds_total{mode=\"idle\"}", alerts["HighCPU"]["expr"])
        self.assertIn("node_memory_MemAvailable_bytes", alerts["HighMemory"]["expr"])
        self.assertIn("node_filesystem_avail_bytes", alerts["DiskSpaceLow"]["expr"])
        self.assertEqual(alerts["InstanceDown"]["labels"]["severity"], "critical")
        self.assertEqual(alerts["HighCPU"]["for"], "5m")
        text = (ROOT / "prometheus" / "alerts.yml").read_text(encoding="utf-8")
        self.assertIn("not customer SLAs", text)
        self.assertIn("Lab sample threshold", text)
        for name, alert in alerts.items():
            self.assertIn("summary", alert["annotations"], name)
            self.assertIn("description", alert["annotations"], name)
            self.assertIn("severity", alert["labels"], name)


class GrafanaTests(unittest.TestCase):
    def test_datasource_uid_matches_dashboard(self) -> None:
        datasource = yaml.safe_load(
            (ROOT / "grafana" / "provisioning" / "datasources" / "datasource.yml").read_text(
                encoding="utf-8"
            )
        )["datasources"][0]
        provider = yaml.safe_load(
            (ROOT / "grafana" / "provisioning" / "dashboards" / "dashboards.yml").read_text(
                encoding="utf-8"
            )
        )["providers"][0]
        dashboard = json.loads(
            (ROOT / "grafana" / "dashboards" / "lab-host-health.json").read_text(encoding="utf-8")
        )

        self.assertEqual(datasource["type"], "prometheus")
        self.assertEqual(datasource["uid"], "prometheus")
        self.assertEqual(datasource["url"], "http://prometheus:9090")
        self.assertEqual(provider["type"], "file")
        self.assertEqual(provider["options"]["path"], "/var/lib/grafana/dashboards")
        self.assertEqual(dashboard["uid"], "labhosthealth")
        self.assertEqual(dashboard["schemaVersion"], 39)
        self.assertGreaterEqual(len(dashboard["panels"]), 4)

        uids = set()
        exprs = []
        for panel in dashboard["panels"]:
            uids.add(panel["datasource"]["uid"])
            for target in panel["targets"]:
                uids.add(target["datasource"]["uid"])
                exprs.append(target["expr"])
        self.assertEqual(uids, {"prometheus"})
        joined = "\n".join(exprs)
        self.assertIn("up{job=\"node\"}", joined)
        self.assertIn("node_cpu_seconds_total", joined)
        self.assertIn("node_memory_MemAvailable_bytes", joined)
        self.assertIn("node_filesystem_avail_bytes", joined)


class SampleAndDocumentTests(unittest.TestCase):
    def test_sample_events_are_labelled_synthetic(self) -> None:
        path = ROOT / "samples" / "uptime_events.csv"
        text = path.read_text(encoding="utf-8")
        self.assertIn("sample_type", text)
        for line in text.splitlines()[1:]:
            if not line.strip():
                continue
            self.assertIn(",synthetic,", line)
        self.assertIn("lab-host.example.com", text)
        self.assertIn("192.0.2.10", text)
        self.assertIn("198.51.100.25", text)
        # RFC 5737 documentation prefixes only, no obvious public customer ranges in this file.
        self.assertNotRegex(text, r"\b(?!192\.0\.2\.|198\.51\.100\.|203\.0\.113\.)\d{1,3}(?:\.\d{1,3}){3}\b")

    def test_ticket_log_rows_are_templates(self) -> None:
        path = ROOT / "tickets" / "ticket-log.csv"
        text = path.read_text(encoding="utf-8")
        self.assertIn("sample_type", text)
        for line in text.splitlines()[1:]:
            if not line.strip():
                continue
            self.assertIn(",sample-template,", line)
            self.assertIn("Not a closed customer incident.", line)

    def test_templates_and_procedures_exist(self) -> None:
        status = (ROOT / "templates" / "status-update.md").read_text(encoding="utf-8")
        follow = (ROOT / "templates" / "follow-up.md").read_text(encoding="utf-8")
        l1 = (ROOT / "docs" / "l1-outage.md").read_text(encoding="utf-8")
        sev1 = (ROOT / "docs" / "severity-1-escalation.md").read_text(encoding="utf-8")
        for text in (status, follow):
            self.assertIn("| Ticket ID | _ |", text)
            self.assertIn("ISO 8601", text)
        self.assertIn("Identify the issue", l1)
        self.assertIn("Escalate, notify and follow up", l1)
        self.assertIn("lab practice timings, not customer SLAs", sev1)
        self.assertIn("Escalate to the relevant team", sev1)
        self.assertIn("Notify stakeholders", sev1)

    def test_readme_is_minimal_and_has_no_client_branding(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8").lower()
        self.assertIn("docker compose", readme)
        self.assertIn("synthetic", readme)
        self.assertNotIn("mykaarma", readme)
        self.assertNotIn("operations analyst", readme)
        self.assertNotIn("status scoreboard", readme)
        self.assertNotIn("todo", readme)

    def test_repo_has_no_em_or_en_dashes(self) -> None:
        offenders = []
        for path in repo_text_files():
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            if EM_DASH in text or EN_DASH in text:
                offenders.append(str(path.relative_to(ROOT)))
        self.assertEqual(offenders, [], "em dash or en dash found")


if __name__ == "__main__":
    unittest.main()
