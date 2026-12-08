"""Which satellites belong to each country's navigation system, and which are in use."""

import re

# CelesTrak's lists of working satellites.
GROUPS = {"gps": "gps-ops", "glonass": "glo-ops", "galileo": "galileo", "beidou": "beidou"}
# Used for NavIC and QZSS, and when a list above cannot be downloaded.
NAMES = {
    "navic": r"^(IRNSS|NVS-)",
    "qzss": r"^QZS",
    "gps": r"^(GPS|NAVSTAR)",
    "glonass": r"GLONASS",
    "galileo": r"GALILEO",
    "beidou": r"^BEIDOU",
}
ORDER = ["navic", "gps", "galileo", "glonass", "beidou", "qzss"]

# NavIC satellites giving position signals, from news reports of ISRO's announcement of
# 4 December 2026. ISRO's other NavIC satellites have failed atomic clocks or other limits.
# Update this by hand when ISRO announces a change.
NAVIC_WORKING = {
    56759,  # NVS-01
    101228,  # NVS-03
    41469,  # IRNSS-1G
    43286,  # IRNSS-1I
}
NAVIC_CHECKED = "9 December 2026"


def build(active: list[dict], groups: dict[str, list[dict]]) -> dict:
    """{system: [orbit record + "working"]}. "working" is None when we do not know."""
    systems = {}
    for key in ORDER:
        records = groups.get(key)
        known = bool(records)
        if not known:
            records = [r for r in active if re.search(NAMES[key], r["OBJECT_NAME"])]
        if key == "navic":
            working = lambda r: r["NORAD_CAT_ID"] in NAVIC_WORKING
        elif key == "qzss":
            working = lambda r: True
        else:
            working = lambda r, known=known: True if known else None
        systems[key] = sorted(
            ({**r, "working": working(r)} for r in records), key=lambda r: r["OBJECT_NAME"]
        )
    return systems
