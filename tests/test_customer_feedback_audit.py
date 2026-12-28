import json
from pathlib import Path
import subprocess
import sys

import pytest


PACKAGE = Path(__file__).resolve().parents[1] / "skills/research/customer-feedback-audit"


def run_tally(csv):
    return subprocess.run(
        [sys.executable, str(PACKAGE / "scripts/tally.py"), str(csv)],
        capture_output=True, text=True,
    )


def test_repeat_tags_overlap_and_untagged_units():
    result = run_tally(PACKAGE / "examples/coded.csv")
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == [
        {"source": "interview", "segment": "member", "units": 1, "themes": {"clear deadline": 1}},
        {"source": "support", "segment": "member", "units": 3, "themes": {"access": 1, "timing": 2}},
    ]


def test_source_local_ids_and_segments(tmp_path):
    data = tmp_path / "coded.csv"
    data.write_text("source,segment,unit,theme\n"
                    "call,buyer,private-id,timing\n"
                    "ticket,buyer,private-id,access\n"
                    "ticket,prospect,other,\n", encoding="utf-8-sig")
    result = run_tally(data)
    assert result.returncode == 0
    assert "private-id" not in result.stdout
    assert [row["themes"] for row in json.loads(result.stdout)] == [
        {"timing": 1}, {"access": 1}, {},
    ]


@pytest.mark.parametrize("rows", [
    "", "source,segment,unit,theme\n",
    "source,unit,theme\nticket,private-id,access\n",
    "source,segment,unit,theme\nticket,buyer,private-id,access,extra\n",
    "source,segment,unit,theme\nticket,buyer,,access\n",
    "source,segment,unit,theme\nticket,buyer,private-id,access\nticket,prospect,private-id,timing\n",
])
def test_invalid_input_returns_no_partial_counts_or_unit_ids(tmp_path, rows):
    data = tmp_path / "invalid.csv"
    data.write_text(rows)
    result = run_tally(data)
    assert result.returncode != 0
    assert not result.stdout
    assert "private-id" not in result.stderr
