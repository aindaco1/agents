"""Check an exported SRT at independently observed picture times."""

import argparse
from bisect import bisect_right
import csv
from pathlib import Path
import re
import sys
from unicodedata import normalize

from check_srt import STAMP, inspect, milliseconds, read_cues


def normalized(text):
    return normalize("NFC", " ".join(text.split()))


def contains_lines(lines, expected):
    """A visual translation may wrap or share a cue with unrelated speech."""
    return any(
        normalized(" ".join(lines[start:end])) == expected
        for start in range(len(lines))
        for end in range(start + 1, len(lines) + 1)
    )


def check_points(cues, table):
    reader = csv.DictReader(table, delimiter="\t", strict=True)
    if reader.fieldnames != ["time", "expect", "text"]:
        raise ValueError("expected tab-separated columns: time, expect, text")
    starts = [cue.start for cue in cues]
    count = 0
    failures = []
    for row in reader:
        if None in row or row["text"] is None:
            raise ValueError(f"row {reader.line_num}: expected three fields")
        stamp, mode, text = row["time"].strip(), row["expect"].strip(), normalized(row["text"])
        if not re.fullmatch(STAMP, stamp):
            raise ValueError(f"row {reader.line_num}: invalid SRT timecode {stamp!r}")
        if mode not in {"show", "hide", "clear"} or (mode == "clear") != (text == ""):
            raise ValueError(f"row {reader.line_num}: use show/hide with text or clear with an empty field")
        point = milliseconds(stamp)
        index = bisect_right(starts, point) - 1
        active = cues[index] if index >= 0 and point < cues[index].end else None
        lines = active.lines if active else []
        if mode == "clear":
            passed = active is None
        else:
            passed = contains_lines(lines, text) == (mode == "show")
        if not passed:
            actual = f"cue {active.number}: {' / '.join(lines)}" if active else "no active cue"
            failures.append(f"{stamp} expected {mode} {text!r}; found {actual}")
        count += 1
    if not count:
        raise ValueError("visual checkpoint file is empty")
    return count, failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("subtitle", type=Path)
    parser.add_argument("checkpoints", type=Path)
    args = parser.parse_args()
    try:
        cues = read_cues(args.subtitle)
        errors, _ = inspect(cues, cps=20, locked=None)
        if errors:
            raise ValueError("invalid subtitle: " + errors[0])
        with args.checkpoints.open(encoding="utf-8-sig", newline="") as table:
            count, failures = check_points(cues, table)
    except (OSError, ValueError, csv.Error) as exc:
        print(exc, file=sys.stderr)
        return 1
    for failure in failures:
        print(failure)
    print(f"{count} visual checkpoints, {len(failures)} mismatches")
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
