#!/usr/bin/env python3
"""Validate voice-call logs and generate campaign monitoring reports.

Uses only the Python standard library and an in-memory SQLite database.
All supplied sample data is synthetic.
"""
from __future__ import annotations

import argparse
import csv
import sqlite3
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

REQUIRED_COLUMNS = ["call_id", "campaign_id", "call_date", "phone", "status", "duration_sec"]
ALLOWED_STATUSES = {"connected", "failed", "no_answer"}
DEFAULT_CONNECTIVITY_MIN = 60.0
DEFAULT_FAILURE_MAX = 30.0


def read_and_validate(path: Path) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Return accepted rows and row-level data-quality issues."""
    accepted: list[dict[str, Any]] = []
    issues: list[dict[str, str]] = []
    seen_call_ids: set[str] = set()

    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("Input CSV is empty or has no header row.")
        missing_columns = [name for name in REQUIRED_COLUMNS if name not in reader.fieldnames]
        if missing_columns:
            raise ValueError("Missing required columns: " + ", ".join(missing_columns))

        for row_number, row in enumerate(reader, start=2):
            errors: list[str] = []
            clean = {key: (row.get(key) or "").strip() for key in REQUIRED_COLUMNS}

            for field in REQUIRED_COLUMNS:
                if not clean[field]:
                    errors.append(f"missing_{field}")

            call_id = clean["call_id"]
            if call_id:
                if call_id in seen_call_ids:
                    errors.append("duplicate_call_id")
                else:
                    seen_call_ids.add(call_id)

            if clean["call_date"]:
                try:
                    datetime.strptime(clean["call_date"], "%Y-%m-%d")
                except ValueError:
                    errors.append("invalid_call_date_use_YYYY-MM-DD")

            if clean["status"] and clean["status"].lower() not in ALLOWED_STATUSES:
                errors.append("invalid_status")
            clean["status"] = clean["status"].lower()

            if clean["duration_sec"]:
                try:
                    duration = int(clean["duration_sec"])
                    if duration < 0:
                        errors.append("negative_duration")
                    clean["duration_sec"] = duration
                except ValueError:
                    errors.append("duration_must_be_integer")

            if errors:
                issues.append({"row_number": str(row_number), "call_id": call_id,
                               "campaign_id": clean["campaign_id"], "issues": ";".join(errors)})
            else:
                accepted.append(clean)

    return accepted, issues


def calculate_metrics(rows: list[dict[str, Any]], connectivity_min: float,
                      failure_max: float) -> list[dict[str, Any]]:
    """Use SQL GROUP BY aggregates to calculate daily campaign KPIs."""
    connection = sqlite3.connect(":memory:")
    connection.execute("""CREATE TABLE calls (
        call_id TEXT PRIMARY KEY, campaign_id TEXT, call_date TEXT,
        phone TEXT, status TEXT, duration_sec INTEGER
    )""")
    connection.executemany(
        "INSERT INTO calls VALUES (?, ?, ?, ?, ?, ?)",
        [(r["call_id"], r["campaign_id"], r["call_date"], r["phone"],
          r["status"], r["duration_sec"]) for r in rows]
    )
    query = """
        SELECT campaign_id, call_date,
               COUNT(*) AS total_calls,
               SUM(CASE WHEN status = 'connected' THEN 1 ELSE 0 END) AS connected_calls,
               SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) AS failed_calls
        FROM calls
        GROUP BY campaign_id, call_date
        ORDER BY call_date, campaign_id
    """
    results: list[dict[str, Any]] = []
    for campaign_id, call_date, total, connected, failed in connection.execute(query):
        connectivity = (connected / total * 100) if total else 0.0
        failure_rate = (failed / total * 100) if total else 0.0
        alerts = []
        if connectivity < connectivity_min:
            alerts.append(f"connectivity_below_{connectivity_min:g}_percent")
        if failure_rate > failure_max:
            alerts.append(f"failure_rate_above_{failure_max:g}_percent")
        results.append({
            "campaign_id": campaign_id, "call_date": call_date,
            "total_calls": total, "connected_calls": connected,
            "failed_calls": failed,
            "connectivity_pct": round(connectivity, 2),
            "failure_rate_pct": round(failure_rate, 2),
            "alert": ";".join(alerts) if alerts else "OK",
        })
    connection.close()
    return results


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def run(input_path: Path, output_dir: Path, connectivity_min: float,
        failure_max: float) -> tuple[int, int, int]:
    accepted, issues = read_and_validate(input_path)
    metrics = calculate_metrics(accepted, connectivity_min, failure_max)
    alerts = [row for row in metrics if row["alert"] != "OK"]

    write_csv(output_dir / "campaign_summary.csv", metrics,
              ["campaign_id", "call_date", "total_calls", "connected_calls",
               "failed_calls", "connectivity_pct", "failure_rate_pct", "alert"])
    write_csv(output_dir / "qa_issues.csv", issues,
              ["row_number", "call_id", "campaign_id", "issues"])
    write_csv(output_dir / "alerts.csv", alerts,
              ["campaign_id", "call_date", "total_calls", "connected_calls",
               "failed_calls", "connectivity_pct", "failure_rate_pct", "alert"])

    report = [
        "VOICE CAMPAIGN MONITORING REPORT",
        "=================================",
        f"Input file: {input_path.name}",
        f"Valid call rows: {len(accepted)}",
        f"Rows with data-quality issues: {len(issues)}",
        f"Campaign/day groups checked: {len(metrics)}",
        f"Groups requiring attention: {len(alerts)}",
        "",
        "Review alerts.csv and qa_issues.csv before closing the related ticket.",
        "Metrics use synthetic sample data unless you supply your own authorized export.",
    ]
    (output_dir / "qa_report.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    return len(accepted), len(issues), len(alerts)


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate call logs and monitor campaign KPIs.")
    parser.add_argument("--input", type=Path, default=Path("data/sample_calls.csv"))
    parser.add_argument("--output", type=Path, default=Path("reports"))
    parser.add_argument("--connectivity-min", type=float, default=DEFAULT_CONNECTIVITY_MIN,
                        help="Alert when connectivity percentage is below this value.")
    parser.add_argument("--failure-max", type=float, default=DEFAULT_FAILURE_MAX,
                        help="Alert when failed-call percentage is above this value.")
    args = parser.parse_args()
    try:
        accepted, issues, alerts = run(args.input, args.output,
                                       args.connectivity_min, args.failure_max)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(f"Valid rows: {accepted} | Rows with issues: {issues} | Alerts: {alerts}")
    print(f"Reports written to: {args.output.resolve()}")


if __name__ == "__main__":
    main()
