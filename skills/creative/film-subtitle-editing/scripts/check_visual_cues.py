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


def check_points(cues, table, positioned_credits=False):
    reader = csv.DictReader(table, delimiter="\t", strict=True)
    fields = ["time", "expect", "text"]
    by_position = positioned_credits and reader.fieldnames == fields + ["position"]
    if reader.fieldnames != fields and not by_position:
        raise ValueError("expected time, expect, text (plus optional position with --positioned-credits)")
    tracks = {"all": cues}
    if positioned_credits:
        tracks = {position: [cue for cue in cues if cue.position == position]
                  for position in ("top", "bottom")}
    starts = {name: [cue.start for cue in track] for name, track in tracks.items()}
    count = 0
    failures = []
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f"row {reader.line_num}: field count differs from header")
        stamp, mode, text = row["time"].strip(), row["expect"].strip(), normalized(row["text"])
        if not re.fullmatch(STAMP, stamp):
            raise ValueError(f"row {reader.line_num}: invalid SRT timecode {stamp!r}")
        if mode not in {"show", "hide", "clear"} or (mode == "clear") != (text == ""):
            raise ValueError(f"row {reader.line_num}: use show/hide with text or clear with an empty field")
        point = milliseconds(stamp)
        positions = tracks.keys()
        if by_position:
            position = row["position"].strip()
            if position not in tracks:
                raise ValueError(f"row {reader.line_num}: position must be top or bottom")
            positions = [position]
        active = []
        for position in positions:
            index = bisect_right(starts[position], point) - 1
            if index >= 0 and point < tracks[position][index].end:
                active.append(tracks[position][index])
        if mode == "clear":
            passed = not active
        else:
            passed = any(contains_lines(cue.lines, text) for cue in active) == (mode == "show")
        if not passed:
            actual = ", ".join(f"cue {cue.number}: {' / '.join(cue.lines)}" for cue in active)
            actual = actual or "no active cue"
            failures.append(f"{stamp} expected {mode} {text!r}; found {actual}")
        count += 1
    if not count:
        raise ValueError("visual checkpoint file is empty")
    return count, failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("subtitle", type=Path)
    parser.add_argument("checkpoints", type=Path)
    parser.add_argument("--positioned-credits", action="store_true",
                        help=r"check concurrent top writing ({\an8}) and bottom dialogue")
    args = parser.parse_args()
    try:
        cues = read_cues(args.subtitle)
        errors, _ = inspect(cues, cps=20, locked=None, positioned_credits=args.positioned_credits)
        if errors:
            raise ValueError("invalid subtitle: " + errors[0])
        with args.checkpoints.open(encoding="utf-8-sig", newline="") as table:
            count, failures = check_points(cues, table, args.positioned_credits)
    except (OSError, ValueError, csv.Error) as exc:
        print(exc, file=sys.stderr)
        return 1
    for failure in failures:
        print(failure)
    print(f"{count} visual checkpoints, {len(failures)} mismatches")
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
