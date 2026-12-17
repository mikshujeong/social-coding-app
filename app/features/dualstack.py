"""Feature: dual-stack public IP detection (IPv4 + IPv6).

Calls ipify twice over HTTPS:
  * api.ipify.org   -> always answers with the caller's IPv4 address
  * api64.ipify.org -> answers with IPv6 if the network has it, else IPv4
"""
import ipaddress

from app import ip_api
from app.config import Settings
from app.display import console, location_table

FEATURE = {
    "command": "myip",
    "title": "Dual-stack public IP detection (IPv4 + IPv6)",
    "author": "Michael Josh M. Madrid",
    "sprint": 2,
}


def get_public_ips(settings: Settings = None) -> dict:
    """Return {"ipv4": str | None, "ipv6": str | None}."""
    settings = settings or Settings.from_env()
    ipv4 = ip_api.get_json(settings.ipify_v4_url, settings).get("ip")
    preferred = ip_api.get_json(settings.ipify_v64_url, settings).get("ip")

    ipv6 = None
    if preferred and ipaddress.ip_address(preferred).version == 6:
        ipv6 = preferred
    return {"ipv4": ipv4, "ipv6": ipv6}


def register(subparsers):
    parser = subparsers.add_parser(FEATURE["command"], help=FEATURE["title"])
    parser.add_argument("--geo", action="store_true", help="also geolocate each address")
    parser.set_defaults(func=run)


def run(args) -> int:
    ips = get_public_ips()
    console.print(f"[bold]Public IPv4:[/bold] [green]{ips['ipv4'] or 'not detected'}[/green]")
    if ips["ipv6"]:
        console.print(f"[bold]Public IPv6:[/bold] [green]{ips['ipv6']}[/green]")
    else:
        console.print("[bold]Public IPv6:[/bold] [yellow]not available on this network[/yellow]")

    if args.geo:
        for label in ("ipv4", "ipv6"):
            if ips[label]:
                data = ip_api.lookup_ip(ips[label])
                console.print(location_table(data, title=f"{label.upper()} location"))
    return 0
