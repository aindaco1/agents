"""Exercise timed credits, dialogue and speaker warnings through the installed CLI format."""

import json
from pathlib import Path
import subprocess
import sys

import pytest


SCRIPTS = Path(__file__).resolve().parents[1] / "skills/creative/film-subtitle-editing/scripts"
TOP = r"{\an8}<i>A production by North Pictures</i>"
CUES = [(1, 8, TOP), (2, 4, "When?"), (5, 7, "Tomorrow.")]


def subtitle(path, cues):
    path.write_text("\n\n".join(
        f"{i}\n00:00:{start:02},000 --> 00:00:{end:02},000\n{body}"
        for i, (start, end, body) in enumerate(cues, 1)
    ), encoding="utf-8-sig")
    return str(path)


def run(script, *args):
    return subprocess.run([sys.executable, str(SCRIPTS / script), *args],
                          capture_output=True, text=True)


def test_positioned_credits_require_explicit_mode_and_do_not_cover_speech(tmp_path):
    track = subtitle(tmp_path / "film.srt", CUES)
    assert run("check_srt.py", track).returncode == 1
    speech = tmp_path / "speech.json"
    speech.write_text(json.dumps([[1, 2], [4, 5], [7, 8]]))
    result = run("check_srt.py", track, "--positioned-credits", "--speech-regions",
                 str(speech), "--min-uncovered", "1")
    assert result.returncode == 0 and "3 windows to review" in result.stdout


@pytest.mark.parametrize("cues", [
    CUES + [(7, 9, TOP)],                  # Nonadjacent overlap on top.
    [(1, 8, "Spoken."), (2, 4, TOP), (5, 7, "Also spoken.")],
    [(2, 4, TOP), (1, 3, "Spoken.")],     # Positions still share a chronological index.
    [(1, 3, r"{\an5}Centered."), (2, 4, "Spoken.")],
])
def test_colliding_or_unsupported_positions_fail(tmp_path, cues):
    result = run("check_srt.py", subtitle(tmp_path / "film.srt", cues), "--positioned-credits")
    assert result.returncode == 1 and "ERROR" in result.stdout


def test_visual_points_check_both_positions_and_the_release_of_each(tmp_path):
    track = subtitle(tmp_path / "film.srt", [(1, 8, TOP), (1, 4, "Tomorrow.")])
    table = tmp_path / "frames.tsv"
    table.write_text("time\texpect\ttext\tposition\n"
                     "00:00:01,000\tshow\tA production by North Pictures\ttop\n"
                     "00:00:02,000\tshow\tTomorrow.\tbottom\n"
                     "00:00:04,000\tclear\t\tbottom\n"
                     "00:00:04,000\tshow\tA production by North Pictures\ttop\n"
                     "00:00:08,000\tclear\t\ttop\n")
    result = run("check_visual_cues.py", track, str(table), "--positioned-credits")
    assert result.returncode == 0 and "5 visual checkpoints, 0 mismatches" in result.stdout
    with table.open("a") as f:
        f.write("00:00:02,000\tshow\tTomorrow.\ttop\n")
    result = run("check_visual_cues.py", track, str(table), "--positioned-credits")
    assert result.returncode == 1 and "1 mismatches" in result.stdout


def test_locked_position_and_embedded_speaker_dash(tmp_path):
    ref = subtitle(tmp_path / "reference.srt", [(1, 3, TOP)])
    track = subtitle(tmp_path / "film.srt", [(1, 3, "Who's there? - It's me.")])
    result = run("check_srt.py", track, "--positioned-credits", "--locked-to", ref)
    assert result.returncode == 1
    assert "position differs" in result.stdout and "possible inline speaker change" in result.stdout


def test_three_column_points_see_credit_through_dialogue_and_after_it(tmp_path):
    track = subtitle(tmp_path / "film.srt", CUES)
    table = tmp_path / "frames.tsv"
    table.write_text("time\texpect\ttext\n"
                     "00:00:02,500\tshow\tA production by North Pictures\n"
                     "00:00:02,500\tshow\tWhen?\n"
                     "00:00:04,000\tshow\tA production by North Pictures\n"
                     "00:00:04,000\thide\tWhen?\n"
                     "00:00:08,000\tclear\t\n")
    result = run("check_visual_cues.py", track, str(table), "--positioned-credits")
    assert result.returncode == 0 and "5 visual checkpoints, 0 mismatches" in result.stdout
