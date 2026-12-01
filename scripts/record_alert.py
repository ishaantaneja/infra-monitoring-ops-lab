#!/usr/bin/env python3
"""Record sample uptime alerts from check-script lines or a labelled sample file.

Output is a CSV and a JSON file. Rows copied from samples/ keep sample_type=synthetic.
Rows produced from a live check are labelled lab-check. Neither is a customer incident.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

FIELDS = [
    "timestamp",
    "sample_type",
    "host",
    "check",
    "status",
    "severity",
    "rtt_ms",
    "message",
]

SEVERITY_FOR_STATUS = {
    "down": "critical",
    "up": "info",
}

ALLOWED_SAMPLE_TYPES = {"synthetic", "lab-check"}
ALLOWED_STATUS = {"up", "down"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        help="CSV or TSV file of check results or synthetic sample events",
    )
    parser.add_argument(
        "--stdin",
        action="store_true",
        help="Read tab-separated check-script lines from stdin",
    )
    parser.add_argument(
        "--output-dir",
        default="output",
        help="Directory for alerts.csv and alerts.json (default: output)",
    )
    return parser.parse_args()


def infer_dialect(header_line: str) -> str:
    return "excel-tab" if header_line.count("\t") >= header_line.count(",") else "excel"


def severity_for(status: str, provided: str | None) -> str:
    if provided:
        return provided
    return SEVERITY_FOR_STATUS.get(status, "info")


def normalise_row(raw: dict[str, str], default_sample_type: str) -> dict[str, str]:
    row = {field: (raw.get(field) or "").strip() for field in FIELDS}
    # Support check-script lines that do not include severity.
    if not row["severity"]:
        row["severity"] = severity_for(row["status"], raw.get("severity"))
    if not row["sample_type"]:
        row["sample_type"] = default_sample_type
    missing = [field for field in ("timestamp", "host", "check", "status") if not row[field]]
    if missing:
        raise ValueError(f"missing required field(s): {', '.join(missing)}")
    if row["status"] not in ALLOWED_STATUS:
        raise ValueError(f"status must be 'up' or 'down', got {row['status']!r}")
    if row["sample_type"] not in ALLOWED_SAMPLE_TYPES:
        raise ValueError(
            f"sample_type must be one of {sorted(ALLOWED_SAMPLE_TYPES)}, got {row['sample_type']!r}"
        )
    return row


def load_table(path: Path) -> list[dict[str, str]]:
    text = path.read_text(encoding="utf-8")
    first = next((line for line in text.splitlines() if line.strip()), "")
    if not first:
        return []
    dialect = infer_dialect(first)
    reader = csv.DictReader(text.splitlines(), dialect=dialect)
    if reader.fieldnames is None:
        raise ValueError(f"{path} has no header row")
    rows = []
    for index, raw in enumerate(reader, start=2):
        try:
            rows.append(normalise_row(raw, default_sample_type="synthetic"))
        except ValueError as exc:
            raise ValueError(f"{path}:{index}: {exc}") from exc
    return rows


def load_check_lines(lines: list[str], source: str) -> list[dict[str, str]]:
    rows = []
    for index, line in enumerate(lines, start=1):
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 6:
            raise ValueError(
                f"{source}:{index}: expected at least 6 tab-separated fields, got {len(parts)}"
            )
        # timestamp sample_type host check status rtt_ms message...
        raw = {
            "timestamp": parts[0],
            "sample_type": parts[1],
            "host": parts[2],
            "check": parts[3],
            "status": parts[4],
            "rtt_ms": parts[5],
            "message": parts[6] if len(parts) > 6 else "",
        }
        try:
            rows.append(normalise_row(raw, default_sample_type="lab-check"))
        except ValueError as exc:
            raise ValueError(f"{source}:{index}: {exc}") from exc
    return rows


def write_output(rows: list[dict[str, str]], output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "alerts.csv"
    json_path = output_dir / "alerts.json"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    json_path.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    return csv_path, json_path


def main() -> int:
    args = parse_args()
    if not args.input and not args.stdin:
        print("Provide --input FILE and/or --stdin.", file=sys.stderr)
        return 2

    rows: list[dict[str, str]] = []
    try:
        if args.input:
            rows.extend(load_table(Path(args.input)))
        if args.stdin:
            rows.extend(load_check_lines(sys.stdin.read().splitlines(), source="stdin"))
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 1

    csv_path, json_path = write_output(rows, Path(args.output_dir))
    down = sum(1 for row in rows if row["status"] == "down")
    print(
        f"Wrote {len(rows)} alert record(s) ({down} down) to {csv_path} and {json_path}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
