"""Feature: batch lookup of many IPs / hostnames with a colored table and CSV export."""
import csv
import socket
import time

from rich.table import Table

from app import ip_api
from app.display import console
from app.errors import IPLookupError

FEATURE = {
    "command": "batch",
    "title": "Batch IP/hostname lookup with colored table and CSV export",
    "author": "Christamyr M. Lee",
    "sprint": 2,
}

COLUMNS = ("target", "ip", "city", "country_name", "org", "asn", "status")


def resolve_target(target: str) -> str:
    """Return an IP for the target; hostnames are resolved with DNS."""
    target = target.strip()
    try:
        return ip_api.validate_ip(target)
    except IPLookupError:
        pass
    try:
        return socket.getaddrinfo(target, None)[0][4][0]
    except (socket.gaierror, IndexError) as exc:
        raise IPLookupError(f"cannot resolve hostname '{target}'") from exc


def read_targets(path: str) -> list:
    """Read one target per line, ignoring blanks and # comments."""
    with open(path, encoding="utf-8") as handle:
        return [line.strip() for line in handle if line.strip() and not line.startswith("#")]


def batch_lookup(targets, delay: float = 1.0, lookup=ip_api.lookup_ip) -> list:
    """Look up every target; failures become rows with status 'error: ...'."""
    rows = []
    for index, target in enumerate(targets):
        if index and delay:
            time.sleep(delay)  # stay under the free API rate limit
        row = {"target": target}
        try:
            data = lookup(resolve_target(target))
            row.update({k: data.get(k) for k in COLUMNS if k in data})
            row["status"] = "ok"
        except IPLookupError as exc:
            row["status"] = f"error: {exc}"
        rows.append(row)
    return rows


def export_csv(rows, path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({col: row.get(col, "") for col in COLUMNS})


def results_table(rows) -> Table:
    table = Table(title="Batch IP lookup", header_style="bold magenta")
    for col in ("Target", "IP", "City", "Country", "Organization", "ASN", "Status"):
        table.add_column(col)
    for row in rows:
        ok = row["status"] == "ok"
        table.add_row(
            row["target"],
            str(row.get("ip") or "-"),
            str(row.get("city") or "-"),
            str(row.get("country_name") or "-"),
            str(row.get("org") or "-"),
            str(row.get("asn") or "-"),
            "[green]ok[/green]" if ok else f"[red]{row['status']}[/red]",
        )
    return table


def register(subparsers):
    parser = subparsers.add_parser(FEATURE["command"], help=FEATURE["title"])
    parser.add_argument("targets", nargs="*", help="IP addresses or hostnames")
    parser.add_argument("--file", help="text file with one target per line")
    parser.add_argument("--csv", help="save the results to this CSV file")
    parser.add_argument("--delay", type=float, default=1.0, help="seconds between API calls")
    parser.set_defaults(func=run)


def run(args) -> int:
    targets = list(args.targets)
    if args.file:
        targets += read_targets(args.file)
    if not targets:
        raise IPLookupError("give at least one target or --file")

    rows = batch_lookup(targets, delay=args.delay)
    console.print(results_table(rows))
    if args.csv:
        export_csv(rows, args.csv)
        console.print(f"Saved {len(rows)} rows to [bold]{args.csv}[/bold]")
    return 0 if all(r["status"] == "ok" for r in rows) else 1
