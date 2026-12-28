"""Scoped Dust Wave client for Codex and Hermes. No dependency or browser session."""
import argparse
import base64
import hashlib
import json
import os
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import re
import sys
import urllib.error
import urllib.request
from uuid import UUID

BASE = "https://flowplan.dustwave.xyz/api/"
ON_MAC = sys.platform == "darwin"
CONFIG = Path.home() / ".config/dustwave/flowplan-workspace"


RECORDS = {"contact": "fpb_", "opportunity": "fpl_", "meeting": "fpm_"}
ROUTES = {"intake/brief": ("brief", "fpr_"), "intake/guide": ("brief", "fpr_"),
          "intake": ("equipment", "fpe_"), "mcp": ("wiki", "fpw_"),
          **{"intake/" + name: (name, prefix) for name, prefix in RECORDS.items()}}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Unexpected redirect")


def private_file(path):
    return not path.is_symlink() and path.is_file() and not (path.stat().st_mode & 0o077)


def credential(purpose, prefix):
    key = "FLOWPLAN_" + purpose.upper()
    # Codex Cloud replaces this opaque value at the HTTPS proxy. Never send
    # it to a listing or fall back to another identity after a failed request.
    if not ON_MAC:
        if purpose == "wiki":
            raise ValueError("Live wiki access is available only on the Mac")
        if os.environ.get("FLOWPLAN_ENVIRONMENT") != "Flowplan Intake":
            raise ValueError("Select Work in > Cloud > Flowplan Intake Lite for live access")
        proxy = os.environ.get(key + "_NETWORK_SECRET", "")
        if not re.fullmatch(r"[!-~]{1,1024}", proxy) or re.match(r"fp[a-z]?_", proxy):
            raise ValueError("Expected a network secret placeholder for " + purpose)
        return proxy
    token = os.environ.get(key + "_TOKEN")
    if not token:
        file = CONFIG / purpose
        if not private_file(file):
            raise ValueError("Missing private credential for " + purpose)
        token = file.read_text().strip()
    if not re.fullmatch(prefix + r"[A-Za-z0-9_-]{40}", token):
        raise ValueError("Wrong credential for " + purpose)
    return token


def call(path, payload=None):
    token = credential(*ROUTES[path])
    req = urllib.request.Request(BASE + path, None if payload is None else json.dumps(payload, ensure_ascii=False).encode(),
                                 headers={"Authorization": "Bearer " + token,
                                          "User-Agent": "DustWave-Agents/1.0", "Content-Type": "application/json"})
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=90) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        raise ValueError(f"Flowplan HTTP {exc.code}. Check scope and current version.") from None


def check_wiki():
    """Probe only the scoped Mac connection, without listing any records."""
    def rpc(method, params):
        result = call("mcp", {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
        if "error" in result:
            raise ValueError("Flowplan handshake failed")
        return result["result"]

    server = rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                "clientInfo": {"name": "flowplan-workspace", "version": "1"}})["serverInfo"]
    tools = sorted(t["name"] for t in rpc("tools/list", {})["tools"])
    if server["name"] != "flowplan" or tools != ["wiki_rows", "wiki_sources"]:
        raise ValueError("Unexpected server or tools for the wiki credential")
    sources = wiki()
    if not isinstance(sources, list) or not all(isinstance(key, str) for key in sources):
        raise ValueError("Invalid collection list")
    return {"workspace": "Dust Wave", "endpoint": BASE + "mcp", "tools": tools,
            "release": None if server["version"] == "dev" else server["version"],
            "collections": sorted(sources), "full_task_access": False,
            "checked_at": datetime.now(ZoneInfo("UTC")).isoformat(timespec="seconds")}


def wiki(source=None, **filters):
    args = {} if not source else dict(source=source, **{k: v for k, v in filters.items() if v is not None})
    result = call("mcp", {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                          "params": {"name": "wiki_rows" if source else "wiki_sources", "arguments": args}})
    if "error" in result or result["result"].get("isError"):
        raise ValueError("Unavailable wiki collection or invalid query")
    return json.loads(result["result"]["content"][0]["text"])


def plan(path):
    data = json.loads(path.read_text())
    if set(data) - {"schema", "request", "existing", "name", "location", "types", "append", "files"}:
        raise ValueError("Unknown intake fields")
    UUID(data["request"])
    if not isinstance(data["schema"], int) or not data["schema"]:
        raise ValueError("Use the current schema")
    files = []
    for f in data.get("files", []):
        local = (path.parent / f["path"]).resolve(strict=True)
        if local.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp", ".pdf"} or not 0 < local.stat().st_size <= 6 * 1024**2:
            raise ValueError("Use a supported file up to 6 MiB")
        content = local.read_bytes()
        files.append(dict(name=local.name, caption=f.get("caption", ""), data=base64.b64encode(content).decode()))
    data["files"] = files
    encoded = json.dumps(data, sort_keys=True).encode()
    if len(files) > 10 or len(encoded) > 12 * 1024**2:
        raise ValueError("Request exceeds attachment limits")
    return data, hashlib.sha256(encoded).hexdigest()


def intake(path, apply=None):
    payload, fingerprint = plan(path)
    if apply is not None:
        if apply != fingerprint:
            raise ValueError("Plan or file changed. Preview again.")
        outcome = call("intake", payload)
        record = outcome["record"]
        current = next((r for r in call("intake")["records"] if r["id"] == record["id"]), None)
        if current != record or any(record.get(k) != payload[k] for k in ("name", "location", "types") if k in payload):
            raise ValueError("Write acknowledged but readback changed. Inspect before retry.")
        return outcome
    inventory = call("intake")
    target = payload.get("existing")
    row = {}
    if target is not None:
        row = next((r for r in inventory["records"] if r["id"] == target["id"]), None)
        if not row or target["stamp"] != row["stamp"]:
            raise ValueError("Inspect the current row before correcting it")
    updated = {**row, **payload}
    if payload["schema"] != inventory["schema"] or not updated.get("name", "").strip():
        raise ValueError("Check the schema and equipment name")
    if updated.get("location") not in inventory["locations"] or not updated.get("types") or set(updated["types"]) - set(inventory["types"]):
        raise ValueError("Use existing locations and types")
    detail = {**payload, "files": [{k: v for k, v in f.items() if k != "data"} for f in payload["files"]]}
    matches = [r["id"] for r in inventory["records"] if (r.get("name") or "").casefold() == updated["name"].casefold()]
    return dict(action="update" if target else "create", current=row, requested=detail,
                public_catalog=updated["location"] == "Dust Wave", same_name=matches, plan_hash=fingerprint)


def check_guidelines(edit, apply):
    """Only reviewed block numbers or literal fragments, never document edits."""
    if edit == "inspect":
        if apply is not None:
            raise ValueError("Guideline inspection is read-only")
        return
    if (not isinstance(edit, dict) or set(edit) != {"revision", "replace"}
            or not isinstance(edit["revision"], str) or not re.fullmatch("[0-9a-f]{64}", edit["revision"])
            or not isinstance(edit["replace"], list) or not 1 <= len(edit["replace"]) <= 256):
        raise ValueError("Inspect the guidelines and select blocks from that revision")
    seen = set()
    for item in edit["replace"]:
        block = item
        if isinstance(item, dict):
            if (set(item) != {"block", "remove"} or not isinstance(item["remove"], str)
                    or not item["remove"].strip() or len(item["remove"]) > 3000):
                raise ValueError("Select a block and the exact guideline text to remove")
            block = item["block"]
        if type(block) is not int or block < 0 or block in seen:
            raise ValueError("Select each guideline block only once")
        seen.add(block)


def capture(kind, path=None, apply=None):
    """Only a separate hash from the preview can authorize a write."""
    if kind not in RECORDS:
        raise ValueError("Unknown destination")
    route = "intake/" + kind
    if path is None:
        if apply is not None:
            raise ValueError("A previewed record is required")
        return call(route)
    if path == Path("-"):
        raw = sys.stdin.buffer.read(32001)
    else:
        if not private_file(path):
            raise ValueError("Use a private JSON file or - for standard input")
        with path.open("rb") as src:
            raw = src.read(32001)
    if len(raw) > 32000:
        raise ValueError("Record exceeds 32000 bytes")
    data = json.loads(raw.decode("utf-8"))
    allowed = {"fields"} if kind == "meeting" else {"fields", "details"}
    if kind == "opportunity":
        allowed.add("guidelines")
    if not isinstance(data, dict) or set(data) - allowed or not isinstance(data.get("fields"), dict):
        raise ValueError("Supply fields and details, plus optional opportunity guidelines. Never include an apply key.")
    if kind == "opportunity" and "closes" in data["fields"]:
        raise ValueError("Application open takes one date. Omit fields.closes and use fields.dueDate for the deadline.")
    if "guidelines" in data:
        check_guidelines(data["guidelines"], apply)
    if kind == "meeting":
        try:
            date.fromisoformat(data["fields"]["date"])
        except (KeyError, ValueError, TypeError):
            raise ValueError("What date did the meeting take place? Use YYYY-MM-DD.") from None
    if apply is not None:
        if not re.fullmatch("[0-9a-f]{64}", apply):
            raise ValueError("Use the hash returned by the preview")
        data["apply"] = apply
    result = call(route, data)
    if not isinstance(result, dict):
        raise ValueError("Unexpected Flowplan response")
    if "guidelines" in data and result.get("action") != "review":
        if data["guidelines"] == "inspect":
            if (result.get("action") != "inspect" or "plan_hash" in result
                    or not isinstance(result.get("blocks"), list)
                    or not re.fullmatch("[0-9a-f]{64}", result.get("revision") or "")):
                raise ValueError("Incomplete guideline inspection")
        elif (result.get("action") not in {"update", "unchanged"} or "append" in result
              or (apply is None and result.get("guidelines", {}).get("replace") != data["guidelines"]["replace"])):
            raise ValueError("Unexpected guideline plan. Inspect the opportunity again.")
    if apply is not None and (result.get("verified") is not True or
                              result.get("action") not in {"create", "update", "unchanged"} or
                              not re.fullmatch(r"https://flowplan\.dustwave\.xyz/#page=[0-9a-f-]{36}&row=[0-9a-f-]{36}",
                                               result.get("url") or "")):
        raise ValueError("Unverified save. Inspect the target before retrying.")
    if kind == "meeting" and apply is not None:
        tasks = result.get("tasks")
        expected = sum(a.get("task") is True for a in data["fields"].get("actions", []))
        if (result.get("action") != "create" or not isinstance(tasks, list) or len(set(tasks)) != expected
                or len(tasks) != expected or any(not re.fullmatch(
                    r"https://flowplan\.dustwave\.xyz/#page=[0-9a-f-]{36}&row=[0-9a-f-]{36}", link) for link in tasks)):
            raise ValueError("Unverified linked tasks. Inspect the meeting before retrying.")
    return result


def brief(on=None, days=7, project=None, full=False):
    """Use Denver calendar days, even when the runtime is in UTC."""
    zone = ZoneInfo("America/Denver")
    today = date.fromisoformat(on) if on else datetime.now(zone).date()
    if not 0 <= days <= 90:
        raise ValueError("Use a horizon of 0 to 90 days")
    end = today + timedelta(days=days)
    data = call("intake/brief")
    projects = {r["id"]: r["name"] for r in data["projects"]}
    if project and project not in projects:
        raise ValueError("Choose an exact project ID from meeting choices")

    def day(value):
        if not value:
            return None
        if len(value) == 10:
            return date.fromisoformat(value)
        instant = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return (instant.astimezone(zone) if instant.tzinfo else instant).date()

    def item(key, r):
        link = BASE[:-4] + "#page=" + data["databases"][key] + "&row=" + r["id"]
        out = {**r, "url": link}
        if "projects" in out:
            out["projects"] = [projects[i] for i in out["projects"]]
        return out

    groups = {}
    def collect(name, key, rows, limit):
        groups[name] = {"count": len(rows), "items": [item(key, r) for r in (rows if full else rows[:limit])]}

    tasks = [r for r in data["tasks"] if not project or project in r["projects"]]
    def deadline(r):
        return day(r.get("end") or r.get("date"))

    def urgency(r):
        rank = next((i for i, text in enumerate(("ultra", "high", "medium", "low"))
                     if text in (r.get("priority") or "").casefold()), 4)
        return rank, r["owner"] != "me", r["name"]

    active = [r for r in tasks if r["owner"] != "other"]
    dated = [r for r in active if deadline(r)]
    collect("due_today", "tasks", sorted([r for r in dated if deadline(r) == today], key=urgency), 12)
    collect("overdue", "tasks", sorted([r for r in dated if deadline(r) < today],
                                      key=lambda r: (-deadline(r).toordinal(), urgency(r))), 10)
    collect("next", "tasks", sorted([r for r in dated if deadline(r) > today and
            (day(r.get("date")) or deadline(r)) <= end], key=lambda r: (deadline(r), urgency(r))), 12)
    collect("undated", "tasks", sorted([r for r in active if not deadline(r)], key=urgency), 10)
    collect("others", "tasks", sorted([r for r in tasks if r["owner"] == "other" and
            (not deadline(r) or deadline(r) <= end)], key=lambda r: (deadline(r) or date.max, urgency(r))), 6)
    meetings = [r for r in data["meetings"] if (not project or project in r["projects"]) and day(r.get("date"))]
    collect("upcoming_notes", "meetings", sorted([r for r in meetings if today <= day(r["date"]) <= end],
                                                key=lambda r: r["date"]), 8)
    collect("recent_notes", "meetings", sorted([r for r in meetings if day(r["date"]) < today],
                                              key=lambda r: r["date"], reverse=True), 5)
    collect("projects", "projects", [r for r in data["projects"] if r["id"] == project or
            (not project and deadline(r) and today <= deadline(r) <= end)], 10)
    if not project:
        calls = []
        for r in data["opportunities"]:
            due = day(r.get("due") or r.get("closes"))
            opens = day(r.get("opens"))
            if due and due < today:
                continue
            if (due and due <= end) or (opens and today <= opens <= end):
                calls.append({**r, "next_change": min(d for d in (opens, due) if d and d >= today).isoformat()})
        collect("opportunities", "opportunities", sorted(calls, key=lambda r: r["next_change"]), 12)
    return {"day": today.isoformat(), "through": end.isoformat(), "zone": zone.key,
            "open_tasks_scanned": len(tasks), **groups}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("guide", help="Read the private workspace guide once for this task")
    sub.add_parser("check", help="Verify the Mac wiki connection without reading records")
    sub.add_parser("sources")
    read = sub.add_parser("rows")
    read.add_argument("source")
    read.add_argument("--limit", type=int, default=10, choices=range(1, 51))
    read.add_argument("--headers", action="store_true")
    read.add_argument("--title")
    read.add_argument("--project")
    read.add_argument("--from", dest="since")
    read.add_argument("--to")
    read.add_argument("--part", choices=["body", "metadata"])
    read.add_argument("--offset", type=int)
    read.add_argument("--version", type=int)
    group = read.add_mutually_exclusive_group()
    group.add_argument("--after")
    group.add_argument("--id")
    sub.add_parser("inventory").add_argument("term", nargs="?", default="")
    write = sub.add_parser("intake")
    write.add_argument("file", type=Path)
    write.add_argument("--apply")
    daily = sub.add_parser("brief", help="Read open work, meeting headers and deadlines")
    daily.add_argument("--date")
    daily.add_argument("--days", type=int, default=7)
    daily.add_argument("--project", type=UUID)
    daily.add_argument("--all", action="store_true", help="Remove display caps within the selected horizon")
    for kind in RECORDS:
        record = sub.add_parser(kind, help="List choices or preview and verify one record")
        record.add_argument("file", type=Path, nargs="?", help="Private JSON file or - for standard input")
        record.add_argument("--apply", metavar="PREVIEW_HASH")
        if kind == "meeting":
            record.add_argument("--read", type=UUID, help="Read an existing note by ID")
    args = parser.parse_args()
    if args.action == "guide":
        if ON_MAC:
            path = CONFIG / "productivity-partner.md"
            if not private_file(path):
                raise ValueError("Missing private workspace guide")
            guide = path.read_bytes().decode()
        else:
            result = call("intake/guide")
            guide = result.get("guide") if isinstance(result, dict) else None
        if not isinstance(guide, str) or not guide.strip():
            raise ValueError("Empty workspace guide")
        sys.stdout.write(guide)
        return
    if args.action == "brief":
        result = brief(args.date, args.days, str(args.project) if args.project else None, args.all)
    elif args.action == "meeting" and args.read:
        if args.file or args.apply:
            parser.error("Read a note separately from previewing or saving a new one")
        result = call("intake/meeting", {"read": str(args.read)})
    elif args.action in RECORDS:
        result = capture(args.action, args.file, args.apply)
    elif args.action == "intake":
        result = intake(args.file, args.apply)
    elif args.action == "inventory":
        result = call("intake")
        result["records"] = [r for r in result["records"] if args.term.casefold() in
                             ((r.get("name") or "") + " " + r["id"]).casefold()]
    elif args.action == "check":
        result = check_wiki()
    elif args.action == "rows":
        if args.part and (not args.id or args.version is None or args.headers):
            parser.error("A part requires --id and --version without --headers")
        result = wiki(args.source, limit=args.limit, after=args.after, id=args.id,
                      projection="headers" if args.headers else None, title=args.title, project=args.project,
                      part=args.part, offset=args.offset, version=args.version, **{"from": args.since, "to": args.to})
    else:
        result = wiki()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError) as exc:
        raise SystemExit(str(exc)) from None
