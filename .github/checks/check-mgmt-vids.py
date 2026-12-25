#!/usr/bin/env python3
"""Check that VLAN IDs in the 4xx management range are unique across locations.

The 4xx range (400-499) is used for management VLANs. A VID in this range must
not be used by more than one location.

If location files are passed as arguments, all locations are still loaded to
find conflicts with them, but only issues involving the passed files are
reported.

Exit codes:
 0 - OK
 1 - duplicate VID found or a checked file could not be read
"""

# pylint: disable=invalid-name,missing-function-docstring,broad-exception-caught
import glob
import os
import sys
from collections import defaultdict

import yaml

MGMT_VID_MIN = 400
MGMT_VID_MAX = 499


def load_location(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def vlan_suffix(ifname):
    if not isinstance(ifname, str) or "." not in ifname:
        return None
    suffix = ifname.rsplit(".", 1)[1]
    if not suffix.isdigit():
        return None
    return int(suffix)


def location_vids(data):
    """Yield (vid, role) for management VIDs in the 4xx range."""
    for network in data.get("networks") or []:
        vid = network.get("vid")
        if isinstance(vid, int) and MGMT_VID_MIN <= vid <= MGMT_VID_MAX:
            yield vid, network.get("role", "unknown")

    # Gateway locations define their management VLAN in the interface name
    # (e.g. eth4.430) instead of a networks entry.
    mgmt = data.get("mgmt")
    if isinstance(mgmt, dict):
        vid = vlan_suffix(mgmt.get("ifname"))
        if vid is not None and MGMT_VID_MIN <= vid <= MGMT_VID_MAX:
            yield vid, "mgmt"


def report_conflict(vid, entries, checked):
    locations = {location for _, location, _ in entries}
    if len(locations) <= 1:
        return False
    if not any(path in checked for path, _, _ in entries):
        return False

    details = ", ".join(
        f"{location} ({path}, role={role})" for path, location, role in sorted(entries)
    )
    print(f"Duplicate: VID {vid} is used in multiple locations: {details}")
    return True


def main():
    all_paths = [os.path.normpath(p) for p in glob.glob("locations/*.yml")]
    if len(sys.argv) > 1:
        checked = {os.path.normpath(p) for p in sys.argv[1:]}
    else:
        checked = set(all_paths)
    paths = sorted(set(all_paths) | checked)

    uses = defaultdict(set)
    issue_found = False

    for path in paths:
        try:
            data = load_location(path)
        except Exception as e:
            if path in checked:
                print(f"Unreadable: {path} could not be loaded: {e}")
                issue_found = True
            continue

        location = data.get("location") or os.path.splitext(os.path.basename(path))[0]
        for vid, role in location_vids(data):
            uses[vid].add((path, location, role))

    for vid in sorted(uses):
        if report_conflict(vid, uses[vid], checked):
            issue_found = True

    if issue_found:
        print(
            f"\nFound issues with management VLAN IDs in range "
            f"{MGMT_VID_MIN}-{MGMT_VID_MAX}"
        )
        sys.exit(1)

    print(
        f"No duplicate VIDs found in range {MGMT_VID_MIN}-{MGMT_VID_MAX} "
        "across locations"
    )


if __name__ == "__main__":
    main()
