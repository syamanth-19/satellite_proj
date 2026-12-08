"""How good is the orbit change detector? Compare it with official manoeuvre logs.

    cd backend && uv run python tools/check_detector.py

The International DORIS Service publishes every engine firing of a few research
satellites. This uses only orbit histories already stored in data/history/, so it
never downloads from Space-Track. Open "Orbit changes" for a satellite to store one.
"""

import json
import math
import sys
from datetime import datetime, timedelta
from pathlib import Path

import httpx

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
from app import maneuvers  # noqa: E402

LOGS_URL = "https://ids-doris.org/documents/BC/satellites/"
LOGS = BACKEND / "data" / "doris"
SATELLITES = {  # NORAD number: log file
    41240: "ja3man.txt",  # Jason-3
    41335: "s3aman.txt",  # Sentinel-3A
    43437: "s3bman.txt",  # Sentinel-3B
    46984: "s6aman.txt",  # Sentinel-6A
    36508: "cs2man.txt",  # CryoSat-2
    54754: "swoman.txt",  # SWOT
    46469: "h2cman.txt",  # HaiYang-2C
    48621: "h2dman.txt",  # HaiYang-2D
}


def log(name):
    file = LOGS / name
    if not file.exists():
        response = httpx.get(LOGS_URL + name, follow_redirects=True, timeout=60)
        response.raise_for_status()
        LOGS.mkdir(parents=True, exist_ok=True)
        file.write_text(response.text)
    return file.read_text()


def burns(text):
    """(time, along-track speed change in m/s) for every burn in a log."""
    for line in text.splitlines():
        words = line.split()
        if len(words) < 12:
            continue
        i = 9 if words[9].isdigit() else 10  # SPOT satellites have an extra column
        count, i = int(words[i + 1]), i + 2
        for _ in range(count):
            year, day, hour, minute = map(int, words[i : i + 4])
            time = datetime(year, 1, 1) + timedelta(days=day - 1, hours=hour, minutes=minute)
            yield time, float(words[i + 7])
            i += 15


def main():
    sizes = [(0.2, "0.2 km or more"), (0.05, "0.05 to 0.2 km"), (0, "under 0.05 km")]
    caught = {label: [0, 0] for _, label in sizes}
    unexplained = 0
    for number, name in SATELLITES.items():
        stored = BACKEND / "data" / "history" / f"{number}.json"
        if not stored.exists():
            print(f"{number}: no stored history, skipped")
            continue
        records = json.loads(stored.read_text())
        points = maneuvers.series(records)
        axis = sum(p["axis"] for p in points) / len(points)
        speed = math.sqrt(maneuvers.EARTH_MU / axis) * 1000
        parse = lambda text: datetime.fromisoformat(text.rstrip("Z"))
        first, last = parse(points[0]["time"]), parse(points[-1]["time"])

        groups = []  # burns less than 12 hours apart are one manoeuvre
        for burn in sorted(burns(log(name))):
            if not first + timedelta(days=2) < burn[0] < last - timedelta(days=2):
                continue
            if groups and burn[0] - groups[-1][-1][0] < timedelta(hours=12):
                groups[-1].append(burn)
            else:
                groups.append([burn])

        events = maneuvers.detect(records)["events"]
        slack = timedelta(days=1)
        used = set()
        for group in groups:
            height = sum(2 * axis * along / speed for _, along in group)  # km
            label = next(label for limit, label in sizes if abs(height) >= limit)
            caught[label][1] += 1
            for i, event in enumerate(events):
                near = (
                    parse(event["from"]) - slack <= group[-1][0]
                    and group[0][0] <= parse(event["to"]) + slack
                )
                same_way = event["kind"] == "tilt" or (event["kind"] == "raise") == (height > 0)
                if i not in used and near and same_way:
                    used.add(i)
                    caught[label][0] += 1
                    break
        extra = [e for i, e in enumerate(events) if i not in used]
        unexplained += len(extra)
        print(f"{number}: {len(groups)} manoeuvres in the log, {len(used)} detected")
        for event in extra:
            print(f"    not in the log: {event['to'][:10]} {event['title']}")

    print("\nDetected, by official change in height:")
    for label, (found, total) in caught.items():
        print(f"  {label:16} {found} of {total}")
    print(f"Detections with no manoeuvre in the log: {unexplained}")


if __name__ == "__main__":
    main()
