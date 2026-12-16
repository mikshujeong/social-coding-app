"""Unit tests for the NETCONF feature (app/features/netconf_device.py).

A fake ncclient session returns canned <rpc-reply> XML, so no router is needed in CI.
"""
import unittest
from unittest.mock import MagicMock

from app.config import Settings
from app.errors import NetconfError
from app.features import netconf_device

HOSTNAME_REPLY = """<?xml version="1.0" encoding="UTF-8"?>
<rpc-reply xmlns="urn:ietf:params:xml:ns:netconf:base:1.0" message-id="1">
  <data>
    <native xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-native">
      <hostname>CSR1kv</hostname>
    </native>
  </data>
</rpc-reply>"""

INTERFACES_REPLY = """<?xml version="1.0" encoding="UTF-8"?>
<rpc-reply xmlns="urn:ietf:params:xml:ns:netconf:base:1.0" message-id="2">
  <data>
    <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
      <interface>
        <name>GigabitEthernet1</name>
        <description>VBox management</description>
        <type xmlns:ianaift="urn:ietf:params:xml:ns:yang:iana-if-type">ianaift:ethernetCsmacd</type>
        <enabled>true</enabled>
        <ipv4 xmlns="urn:ietf:params:xml:ns:yang:ietf-ip">
          <address><ip>192.168.56.101</ip><netmask>255.255.255.0</netmask></address>
        </ipv4>
      </interface>
      <interface>
        <name>Loopback1</name>
        <type xmlns:ianaift="urn:ietf:params:xml:ns:yang:iana-if-type">ianaift:softwareLoopback</type>
        <enabled>false</enabled>
        <ipv4 xmlns="urn:ietf:params:xml:ns:yang:ietf-ip"/>
      </interface>
    </interfaces>
  </data>
</rpc-reply>"""

SINGLE_INTERFACE_REPLY = """<rpc-reply xmlns="urn:ietf:params:xml:ns:netconf:base:1.0"><data>
<interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces"><interface>
<name>GigabitEthernet1</name><enabled>true</enabled></interface></interfaces></data></rpc-reply>"""


def fake_connect(*replies):
    session = MagicMock()
    session.get_config.side_effect = [MagicMock(xml=r) for r in replies]
    connect = MagicMock()
    connect.return_value.__enter__.return_value = session
    return connect, session


class ParserTests(unittest.TestCase):
    def test_parse_hostname(self):
        self.assertEqual(netconf_device.parse_hostname(HOSTNAME_REPLY), "CSR1kv")

    def test_parse_interfaces(self):
        interfaces = netconf_device.parse_interfaces(INTERFACES_REPLY)
        self.assertEqual(len(interfaces), 2)
        self.assertEqual(interfaces[0]["ipv4"], "192.168.56.101/255.255.255.0")
        self.assertTrue(interfaces[0]["enabled"])
        self.assertEqual(interfaces[1]["ipv4"], "unassigned")
        self.assertFalse(interfaces[1]["enabled"])

    def test_single_interface_is_still_a_list(self):
        interfaces = netconf_device.parse_interfaces(SINGLE_INTERFACE_REPLY)
        self.assertEqual([i["name"] for i in interfaces], ["GigabitEthernet1"])


class FetchTests(unittest.TestCase):
    def test_fetch_uses_running_datastore_and_yang_filters(self):
        connect, session = fake_connect(HOSTNAME_REPLY, INTERFACES_REPLY)
        info = netconf_device.fetch_device_info(Settings(netconf_password="x"), connect=connect)

        self.assertEqual(info["hostname"], "CSR1kv")
        self.assertEqual(connect.call_args.kwargs["port"], 830)
        filters = [c.kwargs["filter"] for c in session.get_config.call_args_list]
        self.assertIn("Cisco-IOS-XE-native", filters[0])
        self.assertIn("ietf-interfaces", filters[1])
        self.assertTrue(all(c.kwargs["source"] == "running" for c in session.get_config.call_args_list))

    def test_connection_failure_becomes_netconf_error(self):
        connect = MagicMock(side_effect=OSError("No route to host"))
        with self.assertRaisesRegex(NetconfError, "No route to host"):
            netconf_device.fetch_device_info(Settings(), connect=connect)


if __name__ == "__main__":
    unittest.main()
