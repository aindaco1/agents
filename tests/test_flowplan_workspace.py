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


def test_repository_intake_links_resolve_to_canonical_skills():
    for skill in ("flowplan-business-card", "flowplan-opportunity", "flowplan-workspace"):
        entry = ROOT / ".agents/skills" / skill
        assert entry.is_symlink() and not entry.readlink().is_absolute()
        assert entry.resolve(strict=True) == ROOT / "skills/operations" / skill
        assert (entry / "SKILL.md").is_file()


@pytest.mark.parametrize("kind,skill", [("contact", "flowplan-business-card"),
                                        ("opportunity", "flowplan-opportunity")])
def test_cloud_inline_preview_and_apply(tmp_path, monkeypatch, capsys, kind, skill):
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


def test_cloud_credentials_fail_closed(tmp_path, monkeypatch):
    monkeypatch.setattr(client, "CONFIG", tmp_path)
    monkeypatch.setenv("FLOWPLAN_CONTACT_TOKEN", "fpb_" + "x" * 40)
    for invalid in ("", "line\r\nInjected: value", "fpl_" + "x" * 40):
        monkeypatch.setenv("FLOWPLAN_CONTACT_NETWORK_SECRET", invalid)
        with pytest.raises(ValueError, match="placeholder"):
            client.credential(*client.ROUTES["intake/contact"])
    monkeypatch.delenv("FLOWPLAN_CONTACT_NETWORK_SECRET")
    assert client.credential(*client.ROUTES["intake/contact"]).startswith("fpb_")
    monkeypatch.delenv("FLOWPLAN_WIKI_TOKEN", raising=False)
    monkeypatch.setenv("FLOWPLAN_WIKI_NETWORK_SECRET", "proxy-contact")
    with pytest.raises(ValueError, match="Missing private credential"):
        client.credential(*client.ROUTES["mcp"])
