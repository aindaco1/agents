"""Count de-identified, pre-coded feedback without echoing unit IDs."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


def tally(stream):
    rows = csv.reader(stream, strict=True)
    if next(rows, None) != ["source", "segment", "unit", "theme"]:
        raise ValueError("Expected header source,segment,unit,theme")
    segments = {}
    groups = defaultdict(dict)
    for row in rows:
        if len(row) != 4 or not all(field.strip() for field in row[:3]):
            raise ValueError(f"Expected source, segment, unit and optional theme at line {rows.line_num}")
        source, segment, unit, theme = (field.strip() for field in row)
        if segments.setdefault((source, unit), segment) != segment:
            raise ValueError(f"Conflicting segments for one unit at line {rows.line_num}")
        tags = groups[source, segment].setdefault(unit, set())
        if theme:
            tags.add(theme)
    if not groups:
        raise ValueError("No eligible units")
    result = []
    for (source, segment), units in sorted(groups.items()):
        hits = Counter(tag for tags in units.values() for tag in tags)
        result.append({
            "source": source, "segment": segment, "units": len(units),
            "themes": dict(sorted(hits.items())),
        })
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    try:
        with args.csv.open(encoding="utf-8-sig", newline="") as stream:
            counts = tally(stream)
    except (OSError, csv.Error, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(counts, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
