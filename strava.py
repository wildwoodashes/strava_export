#!/usr/bin/env python3
"""
Sum total cycling distance from a Strava bulk export.

Counts outdoor rides and excludes walks, runs, and indoor/virtual rides.
Prints a per-activity-type breakdown so you can verify and tweak what counts.

No installs needed — uses only the Python standard library.

Usage:
    python strava_miles.py                       # auto-find activities.csv or *.zip in this folder
    python strava_miles.py path/to/activities.csv
    python strava_miles.py path/to/export_12345.zip
"""

import csv
import io
import sys
import zipfile
from collections import defaultdict
from datetime import date
from pathlib import Path

# ---------------------------------------------------------------------------
# CONFIG: which Activity Types count toward your total (case-insensitive).
# Run the script once to see the EXACT type names in your own export
# (shown in the breakdown table), then adjust these two sets.
# ---------------------------------------------------------------------------
INCLUDE_TYPES = {
    "ride",
    "gravel ride",
    "mountain bike ride",
    # "e-bike ride",          # uncomment to count e-bike miles too
}
# Always excluded. "Virtual Ride" is how Zwift / smart-trainer rides appear.
EXCLUDE_TYPES = {
    "virtual ride",
    "walk",
    "run",
    "hike",
    "workout",
}

METERS_PER_MILE = 1609.344
KM_PER_MILE = 1.609344

# Only count activities on or after this date (YYYY-MM-DD).
START_DATE = "2025-10-01"


def find_csv_bytes(arg):
    """Return raw bytes of activities.csv from a csv path, zip path, directory, or cwd."""
    p = Path(arg) if arg else Path(".")
    if p.is_file() and p.suffix.lower() == ".csv":
        return p.read_bytes()
    if p.is_file() and p.suffix.lower() == ".zip":
        with zipfile.ZipFile(p) as z:
            return z.read("activities.csv")
    search_dir = p if p.is_dir() else Path(".")
    direct = search_dir / "activities.csv"
    if direct.exists():
        return direct.read_bytes()
    for zp in sorted(search_dir.glob("*.zip")):
        try:
            with zipfile.ZipFile(zp) as z:
                if "activities.csv" in z.namelist():
                    return z.read("activities.csv")
        except zipfile.BadZipFile:
            continue
    raise SystemExit(
        "Couldn't find activities.csv. Pass the path to activities.csv or your "
        "export .zip, e.g.\n    python strava_miles.py ~/Downloads/export_12345.zip"
    )


def parse(csv_bytes):
    text = csv_bytes.decode("utf-8-sig", errors="replace")
    reader = csv.reader(io.StringIO(text))
    header = next(reader)

    try:
        type_idx = header.index("Activity Type")
    except ValueError:
        raise SystemExit("No 'Activity Type' column — is this a Strava activities.csv?")

    try:
        date_idx = header.index("Activity Date")
    except ValueError:
        raise SystemExit("No 'Activity Date' column — is this a Strava activities.csv?")

    name_idx = header.index("Activity Name") if "Activity Name" in header else None

    # Strava exports usually have two 'Distance' columns; the last one is in meters.
    distance_idxs = [i for i, h in enumerate(header) if h.strip() == "Distance"]
    if not distance_idxs:
        raise SystemExit("No 'Distance' column found.")
    dist_idx = distance_idxs[-1]
    unit = "m" if len(distance_idxs) >= 2 else "auto"

    return list(reader), type_idx, date_idx, name_idx, dist_idx, unit


def to_miles(raw, unit):
    try:
        val = float(raw)
    except (ValueError, TypeError):
        return 0.0
    if unit == "m":
        return val / METERS_PER_MILE
    # Single-column fallback: guess units by magnitude.
    return val / METERS_PER_MILE if val > 1000 else val / KM_PER_MILE


def parse_activity_date(raw):
    """Parse Strava's 'Activity Date' field to a date object, return None on failure."""
    for fmt in ("%b %d, %Y, %I:%M:%S %p", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            from datetime import datetime
            return datetime.strptime(raw.strip(), fmt).date()
        except ValueError:
            continue
    return None


def main():
    args = sys.argv[1:]
    verbose = "-v" in args or "--verbose" in args
    args = [a for a in args if a not in ("-v", "--verbose")]
    arg = args[0] if args else None
    rows, type_idx, date_idx, name_idx, dist_idx, unit = parse(find_csv_bytes(arg))

    cutoff = date.fromisoformat(START_DATE)

    miles_by_type = defaultdict(float)
    count_by_type = defaultdict(int)
    verbose_rows = []
    for row in rows:
        if len(row) <= max(type_idx, date_idx, dist_idx):
            continue
        activity_date = parse_activity_date(row[date_idx])
        if activity_date is None or activity_date < cutoff:
            continue
        atype = row[type_idx].strip()
        miles = to_miles(row[dist_idx], unit)
        miles_by_type[atype] += miles
        count_by_type[atype] += 1
        if atype.lower() in INCLUDE_TYPES and atype.lower() not in EXCLUDE_TYPES:
            name = row[name_idx].strip() if name_idx is not None else ""
            verbose_rows.append((activity_date, atype, miles, name))

    if verbose:
        print(f"\n{'Date':<12}{'Type':<22}{'Miles':>8}   Name")
        print("-" * 72)
        for vdate, vtype, vmiles, vname in sorted(verbose_rows):
            print(f"{str(vdate):<12}{vtype:<22}{vmiles:>8.1f}   {vname}")
        print()

    print(f"\nActivities since: {START_DATE}")
    print(f"Distance column: index {dist_idx} "
          f"({'meters' if unit == 'm' else 'auto-detected units'})\n")
    print(f"{'Activity Type':<28}{'Count':>7}{'Miles':>12}   Counted?")
    print("-" * 64)

    total = 0.0
    for atype in sorted(miles_by_type, key=lambda t: -miles_by_type[t]):
        t = atype.lower()
        counted = t in INCLUDE_TYPES and t not in EXCLUDE_TYPES
        if counted:
            total += miles_by_type[atype]
        print(f"{atype:<28}{count_by_type[atype]:>7}{miles_by_type[atype]:>12.1f}"
              f"   {'yes' if counted else ''}")

    print("-" * 64)
    print(f"\nTOTAL counted miles: {total:,.1f} mi  ({total * KM_PER_MILE:,.1f} km)\n")


if __name__ == "__main__":
    main()
