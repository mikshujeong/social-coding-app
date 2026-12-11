"""Shared terminal UI helpers (colored tables via the `rich` library)."""
from rich.console import Console
from rich.table import Table

console = Console()

LABELS = {
    "ip": "IP address",
    "version": "IP version",
    "city": "City",
    "region": "Region",
    "country_name": "Country",
    "country_code": "Country code",
    "postal": "Postal code",
    "latitude": "Latitude",
    "longitude": "Longitude",
    "timezone": "Time zone",
    "utc_offset": "UTC offset",
    "asn": "ASN",
    "org": "Organization / ISP",
}


def location_table(data: dict, title: str = "IP Geolocation") -> Table:
    """Two-column key/value table for one lookup result."""
    table = Table(title=title, title_style="bold cyan", show_header=True, header_style="bold magenta")
    table.add_column("Field", style="bold")
    table.add_column("Value", style="green")
    for key, label in LABELS.items():
        if key in data:
            value = data.get(key)
            table.add_row(label, "-" if value in (None, "") else str(value))
    return table
