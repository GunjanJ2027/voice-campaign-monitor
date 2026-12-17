# Voice Campaign Monitoring & QA Toolkit

A Python command-line practice project that validates synthetic voice-call CSV exports, calculates daily campaign KPIs with SQLite SQL, and writes QA and threshold-alert reports.

> **Data notice:** All included records are fictional. This is a local learning prototype, not a connection to a live dialer or client system. Do not add personal or client call data to this public repository.

## What it does

1. Reads a CSV containing call IDs, campaign IDs, dates, phone numbers, statuses and durations.
2. Checks required fields, duplicate call IDs, date format, call status and non-negative integer duration.
3. Loads only accepted rows into a temporary in-memory SQLite database.
4. Uses SQL aggregation by campaign and date to calculate total calls, connected calls, failed calls, connectivity percentage and failure percentage.
5. Flags campaign/day groups outside configurable thresholds.
6. Writes `campaign_summary.csv`, `qa_issues.csv`, `alerts.csv` and `qa_report.txt`.

## Requirements

- Python 3.9 or newer
- No third-party Python packages required

Check Python:

```bash
python --version
```

## Run on Windows PowerShell

```powershell
cd voice-campaign-monitor
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m unittest -v
python campaign_monitor.py
```

If PowerShell blocks activation, you can run the program without activating the environment:

```powershell
py -m unittest -v
py campaign_monitor.py
```

## Run on macOS / Linux

```bash
cd voice-campaign-monitor
python3 -m venv .venv
source .venv/bin/activate
python -m unittest -v
python campaign_monitor.py
```

## Options

```bash
python campaign_monitor.py --input data/sample_calls.csv --output reports
python campaign_monitor.py --connectivity-min 65 --failure-max 25
python campaign_monitor.py --input data/sample_calls.csv --output my_reports --connectivity-min 65 --failure-max 25
```

- `--input`: input CSV path. Default: `data/sample_calls.csv`.
- `--output`: output directory. Default: `reports`.
- `--connectivity-min`: alert if connectivity is below this percentage. Default: `60`.
- `--failure-max`: alert if failure rate is above this percentage. Default: `30`.

## Input schema

Required headers: `call_id,campaign_id,call_date,phone,status,duration_sec`.

Dates must be `YYYY-MM-DD`. Status must be `connected`, `failed` or `no_answer`. Duration must be a non-negative integer.

## KPI definitions used here

- Connectivity = connected calls / valid calls × 100.
- Failed-call rate = failed calls / valid calls × 100.

These are illustrative definitions for this project. A real employer may define these metrics differently; confirm the official business definitions before reporting.

## Example result from the included synthetic data

- 13 valid rows
- 3 rows with data-quality issues
- 2 campaign/day groups calculated
- 1 alert group

The sample `CAMP_A` group has 6 valid rows, 3 connected and 2 failed: connectivity is 50.00% and failure rate is 33.33%. It breaches the default 60% minimum connectivity and 30% maximum failure thresholds.

## Automated tests

```bash
python -m unittest -v
```

GitHub Actions also runs the test suite on pushes and pull requests.

## Important limitations

- Uses an in-memory SQLite database; results are not persisted in a database.
- Processes CSV exports only; it does not make calls or integrate with a dialer, CRM, PostgreSQL or Snowflake.
- The KPI formulas and thresholds are practice assumptions, not SquadStack's official definitions or SLAs.
- The sample phone field is required but not validated for a country-specific format.
- Duplicate IDs are reserved on first occurrence, even if that row has another validation issue.
- This prototype does not implement authentication, access controls, audit history, timezone conversion or production monitoring.

## Repository structure

```text
campaign_monitor.py
queries.sql
test_campaign_monitor.py
SOP.md
README.md
data/sample_calls.csv
.github/workflows/python-tests.yml
```
