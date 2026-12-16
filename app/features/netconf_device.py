"""Feature: read a router's hostname and interfaces over NETCONF (YANG models).

Connects to a Cisco IOS XE device (the DEVASC CSR1000v VM or a DevNet
sandbox) on TCP 830 with ncclient and runs <get-config> on the running
datastore, filtered with two YANG models:
  * Cisco-IOS-XE-native  -> <hostname>
  * ietf-interfaces      -> interface name, description, enabled, IPv4
The XML reply is converted to Python dicts with xmltodict.
"""
import xmltodict
from rich.table import Table

from app.config import Settings
from app.display import console
from app.errors import NetconfError

FEATURE = {
    "command": "device",
    "title": "NETCONF: show router hostname and interfaces",
    "author": "Luis Kyle Chong",
    "sprint": 2,
}

HOSTNAME_FILTER = """
<filter>
  <native xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-native">
    <hostname/>
  </native>
</filter>"""

INTERFACES_FILTER = """
<filter>
  <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces"/>
</filter>"""


def _as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _text(value):
    """xmltodict gives either a string or {'#text': ..., '@xmlns': ...}."""
    if isinstance(value, dict):
        return value.get("#text")
    return value


def parse_hostname(reply_xml: str) -> str:
    data = xmltodict.parse(reply_xml)
    native = (data.get("rpc-reply", {}).get("data") or {}).get("native") or {}
    return _text(native.get("hostname")) or "unknown"


def parse_interfaces(reply_xml: str) -> list:
    data = xmltodict.parse(reply_xml)
    container = (data.get("rpc-reply", {}).get("data") or {}).get("interfaces") or {}
    result = []
    for intf in _as_list(container.get("interface")):
        ipv4 = intf.get("ipv4") or {}
        addresses = [
            f"{_text(a.get('ip'))}/{_text(a.get('netmask'))}" for a in _as_list(ipv4.get("address"))
        ]
        result.append(
            {
                "name": _text(intf.get("name")),
                "description": _text(intf.get("description")) or "",
                "enabled": str(_text(intf.get("enabled"))).lower() == "true",
                "ipv4": ", ".join(addresses) or "unassigned",
            }
        )
    return result


def fetch_device_info(settings: Settings = None, connect=None) -> dict:
    """Open a NETCONF session and return {"hostname": ..., "interfaces": [...]}."""
    settings = settings or Settings.from_env()
    if connect is None:
        from ncclient import manager

        connect = manager.connect
    try:
        with connect(
            host=settings.netconf_host,
            port=settings.netconf_port,
            username=settings.netconf_user,
            password=settings.netconf_password,
            hostkey_verify=False,
            device_params={"name": "iosxe"},
            timeout=settings.http_timeout,
        ) as session:
            hostname_reply = session.get_config(source="running", filter=HOSTNAME_FILTER).xml
            interfaces_reply = session.get_config(source="running", filter=INTERFACES_FILTER).xml
    except Exception as exc:  # ncclient raises many transport/auth/RPC types
        raise NetconfError(f"NETCONF to {settings.netconf_host}:{settings.netconf_port} failed: {exc}") from exc

    return {"hostname": parse_hostname(hostname_reply), "interfaces": parse_interfaces(interfaces_reply)}


def register(subparsers):
    parser = subparsers.add_parser(FEATURE["command"], help=FEATURE["title"])
    parser.add_argument("--host", help="override NETCONF_HOST")
    parser.set_defaults(func=run)


def run(args) -> int:
    settings = Settings.from_env()
    if args.host:
        settings = Settings(**{**settings.__dict__, "netconf_host": args.host})
    info = fetch_device_info(settings)

    table = Table(title=f"Device: {info['hostname']} ({settings.netconf_host})", header_style="bold magenta")
    for col in ("Interface", "Description", "IPv4", "Enabled"):
        table.add_column(col)
    for intf in info["interfaces"]:
        state = "[green]yes[/green]" if intf["enabled"] else "[red]shutdown[/red]"
        table.add_row(intf["name"], intf["description"], intf["ipv4"], state)
    console.print(table)
    return 0
