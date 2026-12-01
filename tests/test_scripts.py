"""Run the Linux check scripts and the alert recorder against lab and sample data."""

from __future__ import annotations

import csv
import json
import socket
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK_HOST = ROOT / "scripts" / "check_host.sh"
CHECK_SERVICE = ROOT / "scripts" / "check_service.sh"
RECORD_ALERT = ROOT / "scripts" / "record_alert.py"
SAMPLE_EVENTS = ROOT / "samples" / "uptime_events.csv"


def unused_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class CheckScriptTests(unittest.TestCase):
    def test_check_service_reports_up_and_down(self) -> None:
        port = unused_port()
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("127.0.0.1", port))
        server.listen(1)
        server.settimeout(2)
        try:
            up = subprocess.run(
                [str(CHECK_SERVICE), "--timeout", "2", "127.0.0.1", str(port)],
                check=False,
                capture_output=True,
                text=True,
            )
            # Accept the incoming test connection so the script can finish cleanly.
            try:
                conn, _ = server.accept()
                conn.close()
            except OSError:
                pass
        finally:
            server.close()

        self.assertEqual(up.returncode, 0, up.stderr)
        up_fields = up.stdout.strip().split("\t")
        self.assertGreaterEqual(len(up_fields), 6)
        self.assertEqual(up_fields[1], "lab-check")
        self.assertEqual(up_fields[2], "127.0.0.1")
        self.assertEqual(up_fields[3], f"tcp/{port}")
        self.assertEqual(up_fields[4], "up")

        closed_port = unused_port()
        down = subprocess.run(
            [str(CHECK_SERVICE), "--timeout", "1", "127.0.0.1", str(closed_port)],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(down.returncode, 1, down.stdout + down.stderr)
        down_fields = down.stdout.strip().split("\t")
        self.assertEqual(down_fields[4], "down")

    def test_check_host_tcp_mode_matches_service_check(self) -> None:
        port = unused_port()
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(("127.0.0.1", port))
            server.listen(1)
            server.settimeout(2)
            result = subprocess.run(
                [str(CHECK_HOST), "--timeout", "2", "--port", str(port), "127.0.0.1"],
                check=False,
                capture_output=True,
                text=True,
            )
            try:
                conn, _ = server.accept()
                conn.close()
            except OSError:
                pass

        self.assertEqual(result.returncode, 0, result.stderr)
        fields = result.stdout.strip().split("\t")
        self.assertEqual(fields[4], "up")
        self.assertEqual(fields[3], f"tcp/{port}")

    def test_check_scripts_reject_bad_usage(self) -> None:
        host = subprocess.run(
            [str(CHECK_HOST)],
            check=False,
            capture_output=True,
            text=True,
        )
        service = subprocess.run(
            [str(CHECK_SERVICE), "127.0.0.1", "not-a-port"],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(host.returncode, 2)
        self.assertEqual(service.returncode, 2)


class RecordAlertTests(unittest.TestCase):
    def test_record_synthetic_sample_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output_dir = Path(tmp)
            result = subprocess.run(
                [
                    "python3",
                    str(RECORD_ALERT),
                    "--input",
                    str(SAMPLE_EVENTS),
                    "--output-dir",
                    str(output_dir),
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            csv_path = output_dir / "alerts.csv"
            json_path = output_dir / "alerts.json"
            self.assertTrue(csv_path.is_file())
            self.assertTrue(json_path.is_file())

            with csv_path.open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            payload = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(len(rows), 8)
            self.assertEqual(len(payload), 8)
            self.assertTrue(all(row["sample_type"] == "synthetic" for row in rows))
            self.assertEqual(sum(1 for row in rows if row["status"] == "down"), 4)
            self.assertTrue(any(row["host"] == "lab-host.example.com" for row in rows))
            self.assertTrue(any(row["host"] == "192.0.2.10" for row in rows))
            self.assertIn("Wrote 8 alert record(s) (4 down)", result.stdout)

    def test_record_stdin_check_line(self) -> None:
        line = "2026-12-01T13:00:00+05:30\tlab-check\t127.0.0.1\ttcp/9\tdown\t\tTCP connect to 127.0.0.1:9 failed\n"
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                ["python3", str(RECORD_ALERT), "--stdin", "--output-dir", tmp],
                check=False,
                input=line,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            rows = json.loads((Path(tmp) / "alerts.json").read_text(encoding="utf-8"))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["sample_type"], "lab-check")
            self.assertEqual(rows[0]["status"], "down")
            self.assertEqual(rows[0]["severity"], "critical")

    def test_record_alert_rejects_unknown_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.csv"
            bad.write_text(
                "timestamp,sample_type,host,check,status,severity,rtt_ms,message\n"
                "2026-12-01T13:00:00+05:30,synthetic,lab-host.example.com,icmp,maybe,info,,n\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                ["python3", str(RECORD_ALERT), "--input", str(bad), "--output-dir", tmp],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("status must be", result.stderr)


if __name__ == "__main__":
    unittest.main()
