# Support Queue SQL

A Python/SQLite CLI for practicing operational reporting over a small synthetic support queue. It reports unassigned open tickets, open tickets overdue strictly before an explicit UTC reference time, and mean resolution hours for closed tickets known at that time.

```sh
python3 queue_report.py tickets.csv --as-of 2026-12-26T12:00:00Z
python3 -m unittest -v
```

CSV columns: id, title, created_at, due_at, assignee, closed_at; timestamps are UTC second precision YYYY-MM-DDTHH:MM:SSZ. An empty assignee means unassigned; empty due/closed timestamps mean none. Tickets created after the reference time are excluded; a ticket closed after the reference time is treated as open. An exact deadline is not overdue yet. Average is null when no ticket was closed. Results are deterministic (sorted by ID). Inputs are limited to 256 KiB and 2,000 records. No network, persistence, SLA prediction or real customer data.

Built with AI assistance; the SQL and tests are provided for examination and learning.
