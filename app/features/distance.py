"""Feature: great-circle distance between the locations of two IP addresses."""
import math

from rich.table import Table

from app import ip_api
from app.display import console

FEATURE = {
    "command": "distance",
    "title": "Distance between two IP locations (metric or English units)",
    "author": "Mikaelah Chelzie F. Ablaza",
    "sprint": 2,
}

EARTH_RADIUS_KM = 6371.0088
KM_PER_MILE = 1.609344


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    """Great-circle distance in kilometres between two lat/lon points."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def convert(km: float, units: str) -> float:
    return km / KM_PER_MILE if units == "mi" else km


def register(subparsers):
    parser = subparsers.add_parser(FEATURE["command"], help=FEATURE["title"])
    parser.add_argument("ip_a")
    parser.add_argument("ip_b")
    parser.add_argument("--units", choices=("km", "mi"), default="km", help="km (metric) or mi (English)")
    parser.set_defaults(func=run)


def run(args) -> int:
    a = ip_api.lookup_ip(args.ip_a)
    b = ip_api.lookup_ip(args.ip_b)
    km = haversine_km(a["latitude"], a["longitude"], b["latitude"], b["longitude"])

    table = Table(title="IP-to-IP distance", header_style="bold magenta")
    for col in ("", "IP", "City", "Country", "Lat, Lon"):
        table.add_column(col)
    for label, d in (("A", a), ("B", b)):
        table.add_row(label, d["ip"], str(d["city"]), str(d["country_name"]), f"{d['latitude']}, {d['longitude']}")
    console.print(table)
    console.print(f"[bold]Distance:[/bold] [green]{convert(km, args.units):,.1f} {args.units}[/green]")
    return 0
