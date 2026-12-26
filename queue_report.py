import argparse
import csv
import datetime as dt
import io
import json
from pathlib import Path
import re
import sqlite3

FIELDS = ["id", "title", "created_at", "due_at", "assignee", "closed_at"]
FORMAT = "%Y-%m-%dT%H:%M:%SZ"

def timestamp(value):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", value):
        raise ValueError("invalid UTC timestamp")
    return int(dt.datetime.strptime(value, FORMAT).replace(tzinfo=dt.timezone.utc).timestamp())

def read_rows(path):
    with Path(path).open("rb") as source:
        raw = source.read(262145)
    if len(raw) > 262144:
        raise ValueError("CSV exceeds 256 KiB")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8"), newline=""), strict=True)
    if reader.fieldnames != FIELDS:
        raise ValueError("unexpected CSV header")
    rows, seen = [], set()
    for row in reader:
        if len(rows) >= 2000 or set(row) != set(FIELDS) or any(v is None for v in row.values()):
            raise ValueError("invalid row or row limit exceeded")
        row = {k: v.strip() for k, v in row.items()}
        ident = row["id"]
        if not ident or ident in seen or not row["title"]:
            raise ValueError("missing or duplicate ID or missing title")
        seen.add(ident)
        created = timestamp(row["created_at"])
        due = timestamp(row["due_at"]) if row["due_at"] else None
        closed = timestamp(row["closed_at"]) if row["closed_at"] else None
        if any(v is not None and v < created for v in (due, closed)):
            raise ValueError("due/closed time precedes creation")
        rows.append((ident, row["title"], created, due, row["assignee"] or None, closed))
    return rows

def report(rows, as_of):
    cutoff = timestamp(as_of)
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE tickets (id TEXT PRIMARY KEY, title TEXT NOT NULL, created INTEGER NOT NULL, due INTEGER, assignee TEXT, closed INTEGER)")
        db.executemany("INSERT INTO tickets VALUES (?, ?, ?, ?, ?, ?)", rows)
        open_filter = "created <= ? AND (closed IS NULL OR closed > ?)"
        unassigned = db.execute(f"SELECT id FROM tickets WHERE {open_filter} AND assignee IS NULL ORDER BY id", (cutoff, cutoff))
        overdue = db.execute(f"SELECT id FROM tickets WHERE {open_filter} AND due < ? ORDER BY id", (cutoff, cutoff, cutoff))
        avg = db.execute("SELECT AVG((closed - created) / 3600.0) FROM tickets WHERE closed <= ?", (cutoff,)).fetchone()[0]
        return {"as_of": as_of, "unassigned_open": [r[0] for r in unassigned],
                "overdue_open": [r[0] for r in overdue], "mean_resolution_hours": avg}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file")
    parser.add_argument("--as-of", required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(report(read_rows(args.csv_file), args.as_of), indent=2))
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, f"Input error: {error}\n")

if __name__ == "__main__":
    main()
