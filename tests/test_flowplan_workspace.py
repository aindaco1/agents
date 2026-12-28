"""Offline coverage for the shared client and both routing paths."""
import importlib.util
import io
import json
import sys
from pathlib import Path
from uuid import uuid4

import pytest

ROOT = Path(__file__).resolve().parents[1]
CLIENT = ROOT / "skills/operations/flowplan-workspace/scripts/flowplan.py"
spec = importlib.util.spec_from_file_location("workspace_client", CLIENT)
client = importlib.util.module_from_spec(spec)
spec.loader.exec_module(client)


@pytest.fixture(autouse=True)
def mac(monkeypatch):
    monkeypatch.setattr(client, "ON_MAC", True)


@pytest.fixture
def cloud(monkeypatch):
    monkeypatch.setattr(client, "ON_MAC", False)
    monkeypatch.setenv("FLOWPLAN_ENVIRONMENT", "Flowplan Intake")


def test_two_scopes_and_fixed_destination(tmp_path, monkeypatch):
    monkeypatch.setattr(client, "CONFIG", tmp_path)
    monkeypatch.setenv("FLOWPLAN_EQUIPMENT_TOKEN", "fpw_" + "x"*40)
    monkeypatch.setenv("FLOWPLAN_WIKI_TOKEN", "fpe_" + "x"*40)
    for route in ("mcp", "intake"):
        with pytest.raises(ValueError, match="Wrong credential"):
            client.call(route)
    with pytest.raises(ValueError, match="redirect"):
        client.NoRedirect().redirect_request(None)
    with pytest.raises(KeyError):
        client.call("https://unrelated.invalid")


def test_mcp_reader(monkeypatch):
    def call(path, body):
        assert path == "mcp"
        assert body["params"] == {"name": "wiki_rows", "arguments": {"source": "projects", "limit": 1}}
        return {"result": {"content": [{"text": '{"records": [], "next": null}'}]}}
    monkeypatch.setattr(client, "call", call)
    assert client.wiki("projects", limit=1, after=None)["next"] is None
    monkeypatch.setattr(client, "call", lambda *a: {"result": {"isError": True}})
    with pytest.raises(ValueError):
        client.wiki("unknown")


def test_private_preview_rejects_drift_and_checks_readback(tmp_path, monkeypatch):
    path = tmp_path / "plan.json"
    photo = tmp_path / "front.png"
    photo.write_bytes(b"private bytes")
    row = dict(name="Camera", location="Dust Wave", types=["Camera"], stamp="current", id="unit")
    data = dict(schema=4, name="Camera", location="Dust Wave", types=["Camera"], request=str(uuid4()),
                files=[dict(path="front.png")])
    path.write_text(json.dumps(data))
    writes = []

    def call(route, body=None):
        assert route == "intake"
        if body:
            writes.append(body)
            return {"record": dict(row)}
        return {"schema": 4, "locations": ["Dust Wave"], "types": ["Camera"], "records": [dict(row)]}
    monkeypatch.setattr(client, "call", call)
    view = client.intake(path)
    assert view["public_catalog"] and view["same_name"] == ["unit"]
    assert "data" not in view["requested"]["files"][0]
    photo.write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed"):
        client.intake(path, view["plan_hash"])
    for fields in ({"schema": 3}, {"types": ["Other"]}, {"existing": {"id": "unit", "stamp": "stale"}},
                   {"location": "Unknown"}, {"returned": True}):
        path.write_text(json.dumps({**data, **fields}))
        with pytest.raises(ValueError):
            client.intake(path)
    assert not writes
    path.write_text(json.dumps({**data, "existing": {"id": "unit", "stamp": "current"}}))
    view = client.intake(path)
    assert view["action"] == "update"
    for _ in range(2):
        assert client.intake(path, view["plan_hash"])["record"] == row
    assert writes[0] == writes[1]


@pytest.mark.parametrize("kind,skill,wrong_prefix", [
    ("contact", "flowplan-business-card", "fpl_"),
    ("opportunity", "flowplan-opportunity", "fpb_"),
])
def test_personal_capture_examples(tmp_path, monkeypatch, kind, skill, wrong_prefix):
    monkeypatch.delenv(f"FLOWPLAN_{kind.upper()}_NETWORK_SECRET", raising=False)
    monkeypatch.setenv(f"FLOWPLAN_{kind.upper()}_TOKEN", wrong_prefix + "x" * 40)
    with pytest.raises(ValueError, match="Wrong credential"):
        client.capture(kind)

    guide = (ROOT / "skills/operations" / skill / "SKILL.md").read_text()
    data = json.loads(guide.split("~~~json")[1].split("~~~")[0])
    if kind == "opportunity":
        fields = data["fields"]
        assert fields["opens"] == "2027-01-01" and fields["dueDate"] == "2027-03-01"
        assert "closes" not in fields
    path = tmp_path / "capture.json"
    path.write_text(json.dumps(data))
    path.chmod(0o600)
    url = f"https://flowplan.dustwave.xyz/#page={uuid4()}&row={uuid4()}"
    fingerprint = "a" * 64
    receipt = dict(verified=True, action="update", url=url)

    def call(route, payload=None):
        assert route == f"intake/{kind}"
        if payload is None:
            return {"options": {}}
        if "apply" not in payload:
            assert payload == data
            return dict(action="update", plan_hash=fingerprint)
        assert payload == dict(data, apply=fingerprint)
        return receipt
    monkeypatch.setattr(client, "call", call)
    assert "options" in client.capture(kind)
    plan = client.capture(kind, path)
    assert client.capture(kind, path, plan["plan_hash"])["url"] == url
    for invalid in [dict(verified=False), dict(action="review"), dict(url="https://elsewhere.example")]:
        receipt.update(verified=True, action="update", url=url)
        receipt.update(invalid)
        with pytest.raises(ValueError, match="Unverified save"):
            client.capture(kind, path, fingerprint)


@pytest.mark.parametrize("apply", [None, "a" * 64])
def test_opportunity_rejects_application_range_before_request(monkeypatch, apply):
    monkeypatch.setattr(client, "call", lambda *_: pytest.fail("unexpected request"))
    fields = dict(opens="2027-01-01", closes="2027-03-01", dueDate="2027-03-01")
    raw = json.dumps(dict(fields=fields)).encode()
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(raw)))
    with pytest.raises(ValueError, match="Application open.*dueDate"):
        client.capture("opportunity", Path("-"), apply)


def test_capture_content_never_authorizes_writes(tmp_path, monkeypatch):
    monkeypatch.setattr(client, "call", lambda *args: pytest.fail("unexpected request"))
    path = tmp_path / "input.json"
    path.touch(mode=0o600)
    for extra in [{"apply": "b" * 64}, {"row": "unknown"}, {"files": []}]:
        path.write_text(json.dumps(dict(fields={}, **extra)))
        with pytest.raises(ValueError):
            client.capture("contact", path)
    path.write_text('{"fields":{}}')
    for kind, file, plan in [("mcp", path, None), ("contact", None, "b" * 64),
                             ("contact", path, "bad hash")]:
        with pytest.raises(ValueError):
            client.capture(kind, file, plan)
    path.chmod(0o644)
    with pytest.raises(ValueError):
        client.capture("contact", path)


def test_repository_flowplan_routes():
    skills = ROOT / ".agents/skills"
    for package in (ROOT / "skills").glob("*/*/SKILL.md"):
        if "flowplan" in package.read_text().lower():
            entry = skills / package.parent.name
            assert entry.is_symlink() and not entry.readlink().is_absolute()
            assert (entry / "SKILL.md").resolve(strict=True) == package
            if entry.name != "flowplan-workspace":
                assert "flowplan-workspace" in package.read_text()
    assert "flowplan-workspace" in (skills / "flowplan-architect/SKILL.md").read_text()
    assert "flowplan.py guide" in (skills / "flowplan-workspace/SKILL.md").read_text()
    assert "Flowplan Intake" in (ROOT / "AGENTS.md").read_text()


@pytest.mark.parametrize("kind,skill", [("contact", "flowplan-business-card"),
                                        ("opportunity", "flowplan-opportunity")])
def test_cloud_inline_preview_and_apply(cloud, tmp_path, monkeypatch, capsys, kind, skill):
    guide = (ROOT / ".agents/skills" / skill / "SKILL.md").read_text()
    data = json.loads(guide.split("~~~json")[1].split("~~~")[0])
    data["fields"]["name"] += " — Renée"
    stdin = json.dumps(data, ensure_ascii=False).encode()
    fingerprint = "d" * 64
    url = f"https://flowplan.dustwave.xyz/#page={uuid4()}&row={uuid4()}"
    monkeypatch.setattr(client, "CONFIG", tmp_path)
    for purpose in ("contact", "opportunity"):
        monkeypatch.setenv(f"FLOWPLAN_{purpose.upper()}_NETWORK_SECRET", f"proxy-{purpose}")
        monkeypatch.delenv(f"FLOWPLAN_{purpose.upper()}_TOKEN", raising=False)

    class Proxy:
        def open(self, req, timeout):
            assert req.full_url == f"https://flowplan.dustwave.xyz/api/intake/{kind}"
            assert req.get_header("Authorization") == f"Bearer proxy-{kind}"
            if req.data is None:
                body = {"options": {}}
            elif "apply" not in json.loads(req.data):
                assert json.loads(req.data) == data
                body = {"action": "create", "plan_hash": fingerprint}
            else:
                assert json.loads(req.data) == dict(data, apply=fingerprint)
                body = {"action": "create", "verified": True, "url": url}
            return io.BytesIO(json.dumps(body).encode())

    monkeypatch.setattr(client.urllib.request, "build_opener", lambda *_: Proxy())
    for args, expected in [([], "options"), (["-"], "plan_hash"), (["-", "--apply", fingerprint], "verified")]:
        monkeypatch.setattr(sys, "argv", ["flowplan.py", kind, *args])
        monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(stdin)))
        client.main()
        output = capsys.readouterr().out
        assert "proxy-" not in output and expected in json.loads(output)
    assert not list(tmp_path.iterdir())


def test_cloud_input_does_not_authorize_a_write_or_send_media(monkeypatch):
    monkeypatch.setattr(client, "call", lambda *_: pytest.fail("unexpected request"))
    for extra in (dict(apply="c" * 64), dict(files=["front.jpg"]), dict(photo="private")):
        raw = json.dumps(dict(fields={}, **extra)).encode()
        monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(raw)))
        with pytest.raises(ValueError, match="fields and details"):
            client.capture("contact", Path("-"))
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b" " * 32001)))
    with pytest.raises(ValueError, match="32000"):
        client.capture("opportunity", Path("-"))


def test_cloud_credentials_fail_closed(cloud, tmp_path, monkeypatch):
    monkeypatch.setattr(client, "CONFIG", tmp_path)
    monkeypatch.setenv("FLOWPLAN_CONTACT_TOKEN", "fpb_" + "x" * 40)
    for invalid in ("", "line\r\nInjected: value", "fpl_" + "x" * 40):
        monkeypatch.setenv("FLOWPLAN_CONTACT_NETWORK_SECRET", invalid)
        with pytest.raises(ValueError, match="placeholder"):
            client.credential(*client.ROUTES["intake/contact"])
    monkeypatch.delenv("FLOWPLAN_CONTACT_NETWORK_SECRET")
    with pytest.raises(ValueError, match="placeholder"):
        client.credential(*client.ROUTES["intake/contact"])
    monkeypatch.setenv("FLOWPLAN_WIKI_NETWORK_SECRET", "proxy-wiki")
    with pytest.raises(ValueError, match="Mac"):
        client.credential(*client.ROUTES["mcp"])


@pytest.mark.parametrize("route", ["intake", "intake/contact", "intake/opportunity", "intake/meeting", "intake/brief"])
def test_environment_routing(tmp_path, monkeypatch, route):
    purpose, prefix = client.ROUTES[route]
    monkeypatch.setattr(client, "CONFIG", tmp_path)
    monkeypatch.setenv("FLOWPLAN_ENVIRONMENT", "Flowplan Intake")
    for name, _ in client.ROUTES.values():
        monkeypatch.setenv(f"FLOWPLAN_{name.upper()}_NETWORK_SECRET", "proxy-" + name)
    key = "FLOWPLAN_" + purpose.upper()
    monkeypatch.delenv(key + "_TOKEN", raising=False)
    private = tmp_path / purpose
    private.write_text(prefix + "x" * 40)
    private.chmod(0o600)
    assert client.credential(purpose, prefix) == private.read_text()
    monkeypatch.setattr(client, "ON_MAC", False)
    assert client.credential(purpose, prefix) == "proxy-" + purpose
    monkeypatch.setenv("FLOWPLAN_ENVIRONMENT", "another environment")
    with pytest.raises(ValueError, match="Select"):
        client.credential(purpose, prefix)


def test_brief_inclusive_denver_ranges_and_context(monkeypatch):
    p, other = str(uuid4()), str(uuid4())
    task = dict(id=str(uuid4()), projects=[p], owner="me")
    rows = {
        "databases": {k: str(uuid4()) for k in ("tasks", "projects", "meetings", "opportunities")},
        "projects": [{"id": p, "name": "Film"}, {"id": other, "name": "Other"}],
        "tasks": [dict(task, name="Midnight", date="2027-03-15T05:30:00Z"),
                  dict(task, name="Ongoing", date="2027-03-12", end="2027-03-16"),
                  dict(task, name="Overdue", date="2027-03-13"),
                  dict(task, name="Hand-off", owner="other", date="2027-03-14"),
                  dict(task, name="Next morning", date="2027-03-15T06:00:00Z"),
                  *[dict(task, name=str(i), owner="unassigned", projects=[other]) for i in range(13)]],
        "meetings": [dict(task, name="First", date="2027-03-12"), dict(task, name="Next", date="2027-03-15")],
        "opportunities": [dict(id=p, name="Opening", opens="2027-03-16", closes="2027-05-01"),
                          dict(id=other, name="Ended", due="2027-03-10")],
    }

    def call(path):
        assert path == "intake/brief"
        return rows

    monkeypatch.setattr(client, "call", call)
    result = client.brief("2027-03-14", 2)
    assert result["open_tasks_scanned"] == 18
    assert result["undated"]["count"] == 13 and len(result["undated"]["items"]) == 10
    assert result["due_today"]["items"][0]["name"] == "Midnight"
    assert result["due_today"]["items"][0]["url"].startswith("https://flowplan.dustwave.xyz/#page=")
    assert result["overdue"]["items"][0]["name"] == "Overdue"
    assert [r["name"] for r in result["next"]["items"]] == ["Next morning", "Ongoing"]
    assert result["others"]["count"] == 1
    assert result["recent_notes"]["count"] == result["upcoming_notes"]["count"] == 1
    assert [r["name"] for r in result["opportunities"]["items"]] == ["Opening"]
    assert len(client.brief("2027-03-14", full=True)["undated"]["items"]) == 13
    scoped = client.brief("2027-03-14", project=p)
    assert scoped["undated"]["count"] == 0 and "opportunities" not in scoped
    with pytest.raises(ValueError, match="exact project"):
        client.brief(project="name")


def test_meeting_requires_date_and_explicit_apply(tmp_path, monkeypatch):
    file = tmp_path / "note"
    file.touch(mode=0o600)
    requests = []
    url = "https://flowplan.dustwave.xyz/#page=" + str(uuid4()) + "&row=" + str(uuid4())

    def call(path, data):
        assert path == "intake/meeting"
        requests.append(data)
        if "apply" in data:
            return {"action": "create", "verified": True, "url": url, "tasks": []}
        return {"action": "create", "plan_hash": "b" * 64}

    monkeypatch.setattr(client, "call", call)
    for fields in ({}, {"date": "tomorrow"}, {"date": "2027-02-29"}):
        file.write_text(json.dumps({"fields": fields}))
        with pytest.raises(ValueError, match="What date"):
            client.capture("meeting", file)
    file.write_text(json.dumps({"fields": {}, "apply": "b" * 64}))
    with pytest.raises(ValueError, match="apply"):
        client.capture("meeting", file)
    assert not requests
    note = {"fields": {"name": "Sync", "date": "2027-01-01", "summary": "Reviewed schedule"}}
    file.write_text(json.dumps(note))
    fingerprint = client.capture("meeting", file)["plan_hash"]
    assert "apply" not in requests[-1]
    assert client.capture("meeting", file, fingerprint)["url"] == url
    note["fields"]["actions"] = [{"title": "Follow-up", "task": True}]
    file.write_text(json.dumps(note))
    with pytest.raises(ValueError, match="linked tasks"):
        client.capture("meeting", file, fingerprint)


def test_guide_on_mac_is_private_and_local(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(client, "CONFIG", tmp_path)
    monkeypatch.setattr(client, "call", lambda *_: pytest.fail("Mac must stay offline"))
    monkeypatch.setattr(sys, "argv", ["flowplan.py", "guide"])
    path = tmp_path / "productivity-partner.md"
    path.write_text("Local — preference\n")
    path.chmod(0o600)
    client.main()
    assert capsys.readouterr().out == path.read_text()
    path.chmod(0o644)
    with pytest.raises(ValueError):
        client.main()


def test_cloud_guide_is_fresh_and_uses_only_the_brief_reader(cloud, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(client, "CONFIG", tmp_path)
    monkeypatch.setattr(sys, "argv", ["flowplan.py", "guide"])
    monkeypatch.setenv("FLOWPLAN_BRIEF_NETWORK_SECRET", "proxy-brief")
    stale = tmp_path / "productivity-partner.md"
    stale.write_text("stale")
    responses = iter(["Current — preference\n", "Revised", " "])

    class Reader:
        def open(self, req, timeout):
            assert req.get_method() == "GET"
            assert req.full_url == client.BASE + "intake/guide"
            assert req.headers["Authorization"] == "Bearer proxy-brief"
            return io.BytesIO(json.dumps({"guide": next(responses)}).encode())

    monkeypatch.setattr(client.urllib.request, "build_opener", lambda *_: Reader())
    for value in ("Current — preference\n", "Revised"):
        client.main()
        assert capsys.readouterr().out == value
    with pytest.raises(ValueError, match="Empty"):
        client.main()
    monkeypatch.delenv("FLOWPLAN_BRIEF_NETWORK_SECRET")
    with pytest.raises(ValueError, match="placeholder"):
        client.main()
    assert not capsys.readouterr().out and stale.read_text() == "stale"


def test_cloud_guidelines_inspect_preview_apply_and_recheck(cloud, monkeypatch):
    monkeypatch.setenv("FLOWPLAN_OPPORTUNITY_NETWORK_SECRET", "proxy-opportunity")
    guide = (ROOT / ".agents/skills/flowplan-opportunity/SKILL.md").read_text()
    data = json.loads(guide.split("~~~json")[1].split("~~~")[0])
    url = f"https://flowplan.dustwave.xyz/#page={uuid4()}&row={uuid4()}"
    selection = {"revision": "a" * 64, "replace": [2, 3, 7, {"block": 8, "remove": "Old deadline. "}]}
    assert json.loads(guide.split('like `"guidelines":')[1].split("`")[0].replace(
        "<returned revision>", selection["revision"])) == selection
    seen = []

    class Proxy:
        def open(self, req, timeout):
            assert req.full_url == client.BASE + "intake/opportunity"
            assert req.get_header("Authorization") == "Bearer proxy-opportunity"
            body = json.loads(req.data)
            seen.append(body)
            if body["guidelines"] == "inspect":
                assert body == dict(data, guidelines="inspect")
                result = dict(action="inspect", revision=("a" if len(seen) == 1 else "b") * 64,
                              blocks=[dict(block=8, text="Old deadline. Keep me." if len(seen) == 1 else "Keep me.")])
            elif "apply" not in body:
                assert body == dict(data, guidelines=selection)
                result = dict(action="update", guidelines=selection, plan_hash="d" * 64)
            else:
                assert body == dict(data, guidelines=selection, apply="d" * 64)
                result = dict(action="update", verified=True)
            return io.BytesIO(json.dumps(dict(result, url=url)).encode())

    monkeypatch.setattr(client.urllib.request, "build_opener", lambda *_: Proxy())

    def capture(edit, apply=None):
        raw = json.dumps(dict(data, guidelines=edit)).encode()
        monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(raw)))
        return client.capture("opportunity", Path("-"), apply)

    assert capture("inspect")["revision"] == selection["revision"]
    plan = capture(selection)
    assert capture(selection, plan["plan_hash"])["verified"]
    assert capture("inspect")["blocks"][0]["text"] == "Keep me."


def test_guideline_scope_and_selection_fail_closed(monkeypatch):
    monkeypatch.setattr(client, "call", lambda *_: pytest.fail("unexpected request"))
    selection = dict(revision="a" * 64, replace=[0])

    def capture(edit, kind="opportunity", apply=None):
        raw = json.dumps(dict(fields={}, details={}, guidelines=edit)).encode()
        monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(raw)))
        return client.capture(kind, Path("-"), apply)

    for kind in ("contact", "meeting"):
        with pytest.raises(ValueError):
            capture(selection, kind)
    with pytest.raises(ValueError, match="read-only"):
        capture("inspect", apply="b" * 64)
    for edit in (None, {}, "replace", dict(selection, revision="bad"), dict(selection, html="x")):
        with pytest.raises(ValueError):
            capture(edit)
    for items in ([], [False], [-1], [1, 1], [0, dict(block=0, remove="old")], [dict(block=2, remove="")]):
        with pytest.raises(ValueError):
            capture(dict(selection, replace=items))

    monkeypatch.setattr(client, "call", lambda *_: dict(action="review"))
    assert capture("inspect")["action"] == "review"
    monkeypatch.setattr(client, "call", lambda *_: dict(action="update", append={"overview": "duplicate"}))
    for edit in ("inspect", selection):
        with pytest.raises(ValueError):
            capture(edit)


def test_wiki_connection_never_probes_records_or_accepts_extra_tools(monkeypatch):
    tools = [{"name": "wiki_sources"}, {"name": "wiki_rows"}]
    def exchange(path, payload):
        assert path == "mcp"
        if payload["method"] == "initialize":
            return {"result": {"serverInfo": {"name": "flowplan", "version": "fixture-release"}}}
        if payload["method"] == "tools/list":
            return {"result": {"tools": tools}}
        assert payload["params"]["name"] == "wiki_sources"
        return {"result": {"content": [{"text": '["meetings","tasks-relevant"]'}]}}

    monkeypatch.setattr(client, "call", exchange)
    status = client.check_wiki()
    assert status["release"] == "fixture-release" and not status["full_task_access"]
    assert status["collections"] == ["meetings", "tasks-relevant"] and status["checked_at"]
    tools.append({"name": "cancel_booking"})
    with pytest.raises(ValueError, match="Unexpected"):
        client.check_wiki()
