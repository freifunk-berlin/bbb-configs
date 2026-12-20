#!/usr/bin/env python3
"""
Check for overlapping IPv4/IPv6 prefixes across all location files and
ensure all prefixes are inside the allowed Freifunk Berlin ranges.

Also validate that each network's ipv6_subprefix selects a /64 subnet that
is inside the location's ipv6_prefix. The templates use
ipsubnet('64', ipv6_subprefix), so for a /56 the valid indices are -256..255.

Networks with nat: true may use non-Freifunk IPv4 (e.g. RFC1918) and are
exempt from the Freifunk-range check. Overlaps between two nat prefixes are
ignored across locations (RFC1918 reuse); overlaps within one location or
involving a non-nat prefix are still reported.

If location files are passed as arguments, all locations are still loaded
to find overlaps with them, but only issues involving the passed files are
reported.

Exit codes:
 0 - OK
 1 - any issue found (overlap, out-of-range prefix or invalid ipv6_subprefix)
"""

# pylint: disable=invalid-name,missing-function-docstring,broad-exception-caught
import glob
import ipaddress
import itertools
import os
import sys

import yaml

# Allowed Freifunk ip ranges of Berlin and Fürstenwalde as defined in
# the icvpn meta repo https://github.com/freifunk/icvpn-meta/
ALLOWED_IPV4 = [
    # Berlin
    ipaddress.ip_network("10.31.0.0/16"),
    ipaddress.ip_network("10.36.0.0/16"),
    ipaddress.ip_network("10.230.0.0/16"),
    ipaddress.ip_network("10.248.0.0/14"),
    # Fürstenwalde
    ipaddress.ip_network("10.30.96.0/19"),
]

ALLOWED_IPV6 = [
    # Berlin
    ipaddress.ip_network("2001:bf7:750::/44"),
    ipaddress.ip_network("2001:bf7:760::/44"),
    ipaddress.ip_network("2001:bf7:770::/44"),
    ipaddress.ip_network("2001:bf7:780::/44"),
    ipaddress.ip_network("2001:bf7:790::/44"),
    ipaddress.ip_network("2001:bf7:800::/44"),
    ipaddress.ip_network("2001:bf7:810::/44"),
    ipaddress.ip_network("2001:bf7:820::/44"),
    ipaddress.ip_network("2001:bf7:830::/44"),
    ipaddress.ip_network("2001:bf7:840::/44"),
    ipaddress.ip_network("2001:bf7:850::/44"),
    ipaddress.ip_network("2001:bf7:860::/44"),
]


def load_prefixes(paths, unreadable):
    # entries: (path, prefix_str, network_or_None, is_nat)
    prefixes = []
    location_data = {}
    for p in paths:
        try:
            with open(p, encoding="utf-8") as f:
                location = yaml.safe_load(f) or {}
        except Exception as e:
            print(f"Unreadable: {p} could not be loaded: {e}")
            unreadable.append(p)
            continue

        location_data[p] = location

        # Collect network prefixes from networks[]
        for n in location.get("networks") or []:
            pr = n.get("prefix")
            if not pr:
                continue
            is_nat = bool(n.get("nat"))
            try:
                net = ipaddress.ip_network(pr, strict=False)
            except Exception:
                # treat unparsable prefix as error
                prefixes.append((p, pr, None, is_nat))
                continue
            prefixes.append((p, pr, net, is_nat))

        # Collect top-level ipv6_prefix if present (never nat)
        ipv6 = location.get("ipv6_prefix")
        if ipv6:
            try:
                net = ipaddress.ip_network(ipv6, strict=False)
            except Exception:
                prefixes.append((p, ipv6, None, False))
            else:
                prefixes.append((p, ipv6, net, False))

    return prefixes, location_data


def check_ipv6_subprefixes(location_data, checked) -> bool:
    """Validate that ipv6_subprefix selects a /64 inside the ipv6_prefix."""
    found = False
    for path, location in location_data.items():
        if path not in checked:
            continue

        prefix_str = location.get("ipv6_prefix")
        if not prefix_str:
            continue

        try:
            base = ipaddress.ip_network(prefix_str, strict=False)
        except Exception:
            # already reported as an unparsable prefix by main()
            continue

        if base.prefixlen > 64:
            print(f"OutOfRange: {path}:{prefix_str} is longer than /64")
            found = True
            continue

        count = 1 << (64 - base.prefixlen)

        for network in location.get("networks") or []:
            subprefix = network.get("ipv6_subprefix")
            if subprefix is None:
                continue
            if not -count <= subprefix < count:
                print(
                    f"OutOfRange: {path}: VID {network.get('vid')} "
                    f"({network.get('role')}) ipv6_subprefix {subprefix} "
                    f"not in -{count}..{count - 1} for {prefix_str}"
                )
                found = True

    return found


def is_within_allowed(net: ipaddress._BaseNetwork) -> bool:
    if net.version == 4:
        return any(net.subnet_of(a) for a in ALLOWED_IPV4)
    if net.version == 6:
        return any(net.subnet_of(a) for a in ALLOWED_IPV6)
    return False


def find_overlaps(prefixes, checked) -> bool:
    found = False
    for (path_a, str_a, a, nat_a), (path_b, str_b, b, nat_b) in itertools.combinations(
        prefixes, 2
    ):
        # skip unparsable entries
        if a is None or b is None:
            continue
        if a.version != b.version:
            continue
        if path_a not in checked and path_b not in checked:
            continue
        # Allow the same RFC1918 NAT prefix at different locations
        if nat_a and nat_b and path_a != path_b:
            continue
        try:
            if a.overlaps(b):
                print(f"Overlap: {path_a}:{str_a} overlaps with {path_b}:{str_b}")
                found = True
        except Exception:
            # defensive: ignore weird comparison errors
            continue
    return found


def main():
    all_paths = [os.path.normpath(p) for p in glob.glob("locations/*.yml")]
    if len(sys.argv) > 1:
        checked = {os.path.normpath(p) for p in sys.argv[1:]}
    else:
        checked = set(all_paths)
    paths = sorted(set(all_paths) | checked)

    unreadable = []
    prefixes, location_data = load_prefixes(paths, unreadable)

    issue_found = any(p in checked for p in unreadable)

    # 1) Validate membership in allowed ranges (IPv4 and IPv6)
    for ppath, pstr, net, is_nat in prefixes:
        if ppath not in checked:
            continue
        if net is None:
            print(f"Unparsable: {ppath}:{pstr} could not be parsed as an IP network")
            issue_found = True
            continue

        # nat IPv4 may be RFC1918 (or other non-Freifunk); still check IPv6
        if is_nat and net.version == 4:
            continue

        if not is_within_allowed(net):
            print(
                f"OutOfRange: {ppath}:{pstr} not inside allowed Freifunk Berlin ranges"
            )
            issue_found = True

    # 2) Validate that ipv6_subprefix selects a /64 inside ipv6_prefix
    if check_ipv6_subprefixes(location_data, checked):
        issue_found = True

    # 3) Detect overlaps within each IP family
    if find_overlaps(prefixes, checked):
        issue_found = True

    if issue_found:
        print(
            "One or more issues found "
            "(overlaps, out-of-range prefixes or invalid ipv6_subprefix)"
        )
        sys.exit(1)

    print(
        "No issues: prefixes are inside allowed ranges, "
        "ipv6_subprefix values are valid and no overlaps detected"
    )
    sys.exit(0)


if __name__ == "__main__":
    main()
