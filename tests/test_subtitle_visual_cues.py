"""Check visible words independently of speech and cue numbering."""

from pathlib import Path
import subprocess
import sys

import pytest


SCRIPT = (Path(__file__).resolve().parents[1] / "skills/creative/film-subtitle-editing"
          / "scripts/check_visual_cues.py")
SRT = """1
00:00:01,000 --> 00:00:02,000
<i>Entrée</i>
<i>des artistes</i>

2
00:00:02,000 --> 00:00:03,000
<i>Entrée des artistes</i>
Are you there?

3
00:00:03,000 --> 00:00:04,000
Are you there?

4
00:00:06,000 --> 00:00:07,000
<i>Entrée des artistes</i>
"""


def run(tmp_path, rows, subtitle=SRT):
    film = tmp_path / "export.srt"
    film.write_text(subtitle, encoding="utf-8-sig")
    points = tmp_path / "frames.tsv"
    points.write_text("time\texpect\ttext\n" + rows, encoding="utf-8-sig")
    return subprocess.run([sys.executable, str(SCRIPT), str(film), str(points)],
                          capture_output=True, text=True)


def test_reveal_wrap_competing_dialogue_and_reprise(tmp_path):
    rows = ("00:00:00,999\tclear\t\n00:00:01,000\tshow\tEntrée des artistes\n"
            "00:00:02,000\tshow\tEntrée des artistes\n00:00:03,000\thide\tEntrée des artistes\n"
            "00:00:05,999\tclear\t\n00:00:06,000\tshow\tEntrée des artistes\n")
    result = run(tmp_path, rows)
    assert result.returncode == 0 and "6 visual checkpoints, 0 mismatches" in result.stdout


def test_early_reveal_missing_reprise_and_unrelated_speech_fail(tmp_path):
    points = ("00:00:01,150\thide\tEntrée des artistes\n00:00:03,200\tshow\tEntrée des artistes\n"
              "00:00:06,100\tshow\tEntrée des artistes\n00:00:03,200\tclear\t\n"
              "00:00:01,250\tshow\tartistes\n")
    result = run(tmp_path, points, SRT.split("\n4\n")[0])
    assert result.returncode == 1 and "5 visual checkpoints, 5 mismatches" in result.stdout
    assert "no active cue" in result.stdout and "cue 3: Are you there?" in result.stdout


@pytest.mark.parametrize("rows", ["", "not-a-time\tshow\tOne\n", "00:00:01,000\tshow\t\n",
                                  "00:00:01,000\tclear\tunexpected\n",
                                  "00:00:01,000\tshow\n", "00:00:01,000\tshoe\tOne\n"])
def test_invalid_observations_fail(tmp_path, rows):
    result = run(tmp_path, rows)
    assert result.returncode == 1 and result.stderr
