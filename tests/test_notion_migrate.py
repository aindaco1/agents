"""Offline checks for the shared Notion migration procedure."""

import csv
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest


SKILL = Path(__file__).resolve().parents[1] / "skills/operations/notion-migrate"
SCRIPTS = SKILL / "scripts"


def run(tool, *args, status=0):
    result = subprocess.run(
        [sys.executable, "-B", SCRIPTS / tool, *args],
        capture_output=True,
        text=True,
        env={"PYTHONUTF8": "1"},
    )
    assert result.returncode == status, result.stderr or result.stdout
    return result.stderr if status and not result.stdout else result.stdout


@pytest.fixture
def capture(monkeypatch):
    spec = importlib.util.spec_from_file_location("capture", SCRIPTS / "capture.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module.opener, "open", lambda *a, **k: pytest.fail("network access"))
    old_mask = os.umask(0o077)
    try:
        yield module
    finally:
        os.umask(old_mask)


@pytest.mark.parametrize("selection", [{"only": []}, {"only": "a" * 32}, {"ids": ["a" * 32]}])
def test_invalid_selection_never_expands_to_whole_source(capture, monkeypatch, tmp_path, selection):
    monkeypatch.setattr(capture, "api", lambda *a: pytest.fail("unexpected Notion request"))
    table = {"name": "Tasks", "id": "b" * 32, **selection}
    with pytest.raises(ValueError):
        capture.capture({"tables": [table]}, tmp_path / "snapshot")


def test_scoped_capture_paginates_and_resumes(capture, monkeypatch, tmp_path):
    table, first, second = "a" * 32, "b" * 32, "c" * 32
    scope = {"tables": [{"name": "Tasks", "id": table, "only": [first, second]}]}
    path = tmp_path / "snapshot"
    calls = []

    def api(route):
        calls.append(route)
        if route == f"data_sources/{table}":
            return {
                "id": table,
                "properties": {"": {"type": "title"}, "Links": {"type": "relation"}},
            }
        if route in (f"pages/{first}", f"pages/{second}"):
            return {
                "id": route.split("/")[1],
                "last_edited_time": "2026-01-02T03:04:00Z",
                "parent": {"data_source_id": table},
                "properties": {
                    "": {"type": "title", "title": []},
                    "Links": {
                        "type": "relation",
                        "id": "%3Ab",
                        "has_more": route.endswith(first),
                        "relation": [],
                    },
                },
            }
        if route.startswith(f"pages/{first}/properties/%3Ab?"):
            more = "start_cursor=next" not in route
            ids = range(100) if more else range(100, 146)
            return {
                "results": [{"relation": {"id": f"{i:032x}"}} for i in ids],
                "has_more": more,
                "next_cursor": "next" if more else None,
            }
        if route == f"pages/{second}/markdown" and calls.count(route) == 1:
            raise TimeoutError
        assert route.endswith("/markdown")
        return {"markdown": "Checklist"}

    monkeypatch.setattr(capture, "api", api)
    with pytest.raises(TimeoutError):
        capture.capture(scope, path)
    assert not (path / "snapshot.json").exists()
    with pytest.raises(ValueError, match="Scope changed"):
        capture.capture({"pages": [first]}, path, resume=True)
    capture.capture(scope, path, resume=True)
    rows = json.loads((path / "snapshot.json").read_text())["tables"][0]["rows"]
    assert [r["id"] for r in rows] == [first, second]
    assert len(rows[0]["properties"]["Links"]["relation"]) == 146
    assert calls.count(f"pages/{first}/markdown") == 1


def test_fail_closed_on_partial_results(capture, monkeypatch, tmp_path):
    response = {"has_more": True, "next_cursor": "loop", "results": []}
    monkeypatch.setattr(capture, "api", lambda *a: response)
    with pytest.raises(ValueError, match="cursor"):
        list(capture.items("sample"))
    response.update(truncated=True)
    with pytest.raises(ValueError, match="Incomplete body"):
        capture.read_page({"id": "a" * 32, "properties": {}}, tmp_path)
    with pytest.raises(ValueError, match="Unexpected file host"):
        capture.download("https://notion.so.example.invalid/file", "test", tmp_path)


@pytest.mark.parametrize("target", ["flowplan", "nootion"])
def test_demo_package_preserves_ids_dates_files_and_exceptions(tmp_path, target):
    src, out = tmp_path / "snapshot", tmp_path / "package"
    run("demo.py", src)
    run("prepare.py", src, out, "--target", target)
    ledger = json.loads((out / "ledger.json").read_text())
    summary = ledger["summary"]
    assert (summary["rows"], summary["links"], summary["unresolved"]) == (147, 293, 1)
    (missing,) = [x["target"] for x in ledger["review"] if x["issue"] == "target outside capture"]
    archive = out / f"{target}.zip"
    assert ledger["archive_sha256"] == hashlib.sha256(archive.read_bytes()).hexdigest()
    with zipfile.ZipFile(archive) as z:
        assert not any(p.endswith(".json") or missing.encode() in z.read(p) for p in z.namelist())
        (asset,) = ledger["assets"]
        assert hashlib.sha256(z.read(asset)).hexdigest() == Path(asset).stem

        def rows(table):
            (path,) = [p for p in z.namelist() if p.startswith(table + " ") and p.endswith(".csv")]
            return list(csv.DictReader(io.StringIO(z.read(path).decode())))

        (project,) = rows("Projects")
        tasks = rows("Tasks")
        assert project["Checkout"] == "2026-12-14"
        assert project["Checkout (end)"] == "2026-12-17"
        assert tasks[0]["Name"] != tasks[1]["Name"]
        ids = [r["Notion source ID"] for r in tasks]
        assert len(set(ids)) == 146
        assert tasks[2]["Parent"] == ""
        if target == "flowplan":
            assert all(f"https://www.notion.so/{key})" in project["Tasks"] for key in ids)
            assert tasks[1]["Parent"].endswith(ids[0] + ")")
            assert any(p.endswith(".html") for p in z.namelist())
        else:
            assert project["Tasks"].split(", ") == ids
            assert asset.endswith(".bin")
    (src / "assets" / Path(asset).stem).write_bytes(b"changed")
    assert "changed file bytes" in run("prepare.py", src, tmp_path / "retry", status=1)


def test_readback_checks_real_ids_content_and_dates(tmp_path):
    src, out, readback = tmp_path / "snapshot", tmp_path / "flow", tmp_path / "readback"
    src.mkdir()
    readback.mkdir()
    sid, rid = "1" * 32, "2" * 32
    props = {
        "Name": {"type": "title", "title": [{"plain_text": "Shoot"}]},
        "Project ": {"type": "relation", "relation": [{"id": rid}]},
        "Start": {"type": "date", "date": {"start": "2026-12-01"}},
    }
    table = {
        "id": sid,
        "name": "Projects",
        "schema": {k: {"type": v["type"]} for k, v in props.items()},
        "rows": [{"id": rid, "properties": props, "markdown": "Check equipment"}],
    }
    (src / "snapshot.json").write_text(json.dumps({"format": 1, "tables": [table]}))
    run("prepare.py", src, out)
    row = {
        "id": "imported",
        "content": "<p>Check equipment</p>",
        "preview": {},
        "cells": {"title": "Shoot", "source": rid, "link": ["imported"], "start": "2026-12-01"},
    }
    data = {
        "page": {"id": "projects", "kind": "database", "title": "Projects"},
        "database": {
            "fields": [
                {"id": "title", "name": "Name", "type": "text"},
                {"id": "source", "name": "Notion source ID", "type": "text"},
                {"id": "link", "name": "Project", "type": "relation", "relationPage": "projects"},
                {"id": "start", "name": "Start", "type": "date"},
            ]
        },
        "rows": [row],
    }
    page = readback / "projects.json"
    page.write_text(json.dumps(data))
    assert json.loads(run("verify.py", out, readback))["linked_references"] == 1
    row["cells"].update(link=["wrong"], start="2026-12-02")
    row["content"] = "<p></p>"
    page.write_text(json.dumps(data))
    report = json.loads(run("verify.py", out, readback, status=1))
    assert not report["structural_match"] and report["mismatch_count"] == 3
