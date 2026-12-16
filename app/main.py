"""CodeHuddle command-line entry point.

    python -m app.main lookup 8.8.8.8
    python -m app.main features

Plug-in architecture: every module in app/features/ that defines FEATURE and
register(subparsers) is discovered automatically and becomes a sub-command.
Team members add a feature by adding ONE new file, so parallel feature
branches rarely touch the same lines (fewer merge conflicts).
"""
import argparse
import importlib
import json
import pkgutil
import sys

from rich.table import Table

import app.features as features_pkg
from app import __version__, ip_api
from app.display import console, location_table
from app.errors import AppError


def load_features():
    """Import every feature plug-in in app/features/, sorted by command name."""
    modules = []
    for info in pkgutil.iter_modules(features_pkg.__path__):
        if info.name.startswith("_"):
            continue
        module = importlib.import_module(f"{features_pkg.__name__}.{info.name}")
        if hasattr(module, "FEATURE") and hasattr(module, "register"):
            modules.append(module)
    return sorted(modules, key=lambda m: m.FEATURE["command"])


def cmd_lookup(args) -> int:
    data = ip_api.lookup_ip(args.ip)
    if args.json:
        print(json.dumps(data, indent=2))
    else:
        console.print(location_table(data))
    return 0


def cmd_features(args) -> int:
    """List installed features and who built them - the 'social' in social coding."""
    table = Table(title="CodeHuddle features", header_style="bold magenta")
    for column in ("Command", "Feature", "Built by", "Sprint"):
        table.add_column(column)
    table.add_row("lookup", "Base IP geolocation REST script", "Team (base)", "1")
    for module in args.loaded_features:
        meta = module.FEATURE
        table.add_row(meta["command"], meta["title"], meta["author"], str(meta.get("sprint", "-")))
    console.print(table)
    return 0


def build_parser(features=None) -> argparse.ArgumentParser:
    features = load_features() if features is None else features
    parser = argparse.ArgumentParser(
        prog="codehuddle",
        description="Social coding collaboration app - IP geolocation REST client with team-built plug-ins.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    lookup = sub.add_parser("lookup", help="Geolocate an IPv4/IPv6 address (default: your public IP)")
    lookup.add_argument("ip", nargs="?", help="IP address to look up")
    lookup.add_argument("--json", action="store_true", help="print raw JSON instead of a table")
    lookup.set_defaults(func=cmd_lookup)

    listing = sub.add_parser("features", help="List installed feature plug-ins and their authors")
    listing.set_defaults(func=cmd_features, loaded_features=features)

    for module in features:
        module.register(sub)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args) or 0
    except AppError as exc:
        console.print(f"[bold red]Error:[/bold red] {exc}")
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
