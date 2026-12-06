"""Check Linux network namespace state without sending network traffic."""
import json
import socket
import sys
from pathlib import Path


def valid_report(report):
    if not isinstance(report, dict):
        return False
    interfaces = report.get('interfaces', [])
    flags = report.get('interface_flags', {})
    if (not isinstance(interfaces, list) or not isinstance(flags, dict)
            or not all(isinstance(name, str) and name for name in interfaces)
            or len(interfaces) != len(set(interfaces))
            or not all(type(value) is int and value >= 0 for value in flags.values())
            or not all(isinstance(report.get(key), list) and all(isinstance(name, str) for name in report[key])
                       for key in ('ipv4_route_interfaces', 'ipv6_route_interfaces'))):
        return False
    if not interfaces or 'lo' not in interfaces or set(interfaces) != set(flags):
        return False
    if report.get('error') or report.get('schema') != 2:
        return False
    if not flags['lo'] & 1:
        return False
    # IFF_UP = 0x1. Dormant kernel tunnel devices are not active links.
    return (all(name == 'lo' or not (value & 1) for name, value in flags.items())
            and all(name == 'lo' for name in report['ipv4_route_interfaces'])
            and all(name == 'lo' for name in report['ipv6_route_interfaces']))


def inspect_network():
    report = {'schema': 2, 'isolated': False}
    try:
        interfaces = [name for _, name in socket.if_nameindex()]
        report['interfaces'] = interfaces
        report['interface_flags'] = {name: int((Path('/sys/class/net') / name / 'flags').read_text().strip(), 16) for name in interfaces}
        rows = Path('/proc/net/route').read_text().splitlines()
        if not rows or not rows[0].startswith('Iface'):
            raise ValueError('Unexpected IPv4 routing table')
        report['ipv4_route_interfaces'] = [row.split()[0] for row in rows[1:] if row.strip()]
        ipv6 = Path('/proc/net/ipv6_route')
        report['ipv6_route_interfaces'] = [row.split()[-1] for row in ipv6.read_text().splitlines() if row.strip()]
        report['isolated'] = valid_report(report)
    except (OSError, ValueError, KeyError) as exc:
        report['error'] = str(exc)
    return report


if __name__ == '__main__':
    report = inspect_network()
    Path(sys.argv[1]).write_text(json.dumps(report, indent=2) + '\n')
    if not report['isolated']:
        raise SystemExit('Network isolation not enforced; refusing to execute generated tests')
