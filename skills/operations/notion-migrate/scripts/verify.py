"""Compare Flowplan page-data JSON files from an isolated import to the local ledger."""
import argparse, json, sys, re, html
from pathlib import Path
from prepare import digest
from capture import uid


def nonempty(markup):
    if not isinstance(markup, str):
        return False
    cleaned = html.unescape(re.sub(r"<[^>]*>", "", markup)).strip()
    return bool(
        cleaned or re.search(r"<(?:img|video|audio|iframe|embed)\b", markup, re.I)
    )


def verify(folder, readback, files=None):
    ledger = json.loads((folder / "ledger.json").read_text())
    if ledger["target"] != "flowplan":
        raise ValueError("Flowplan ledger required")
    if digest(folder / "flowplan.zip") != ledger["archive_sha256"]:
        raise ValueError("ZIP checksum mismatch")
    pages = {}
    for path in readback.glob("*.json"):
        p = json.loads(path.read_text())
        key = p["page"]["title"]
        if key in pages:
            raise ValueError("Duplicate target page name")
        pages[key] = p
    issues = []
    if not pages:
        raise ValueError("No target pages")
    mapping = {}
    records = {}
    dbmap = {}
    attachments = set()
    for page in pages.values():
        for f in page.get("files", []) + page.get("images", []):
            attachments.add(f.get("name", ""))
    for rid, name in ledger["pages"].items():
        if name not in pages or pages[name]["page"]["kind"] != "document":
            issues.append("missing page " + rid)
        elif rid in ledger.get("page_bodies", []) and not nonempty(
            pages[name].get("html")
        ):
            issues.append("missing document body " + rid)
    for tid, t in ledger["tables"].items():
        if t["name"] not in pages:
            issues.append("missing table " + tid)
            continue
        p = pages[t["name"]]
        if p["page"]["kind"] != "database":
            issues.append("wrong page kind " + tid)
            continue
        dbmap[tid] = p["page"]["id"]
        fields = {f["name"]: f for f in p["database"]["fields"]}
        if len(fields) != len(p["database"]["fields"]):
            raise ValueError("Duplicate field names")
        for field, kind in t["fields"].items():
            if field not in fields:
                issues.append("missing field in " + tid)
                continue
            expected_type = {
                "date": "date",
                "checkbox": "checkbox",
                "status": "select",
                "select": "select",
                "multi_select": "multiselect",
                "number": "number",
                "phone_number": "phone",
                "email": "email",
                "url": "url",
            }.get(kind)
            if expected_type and fields[field]["type"] != expected_type:
                issues.append("wrong field type in " + tid + " / " + field)
        if "Notion source ID" not in fields:
            continue
        for row in p["rows"]:
            try:
                sr = uid(row["cells"][fields["Notion source ID"]["id"]])
            except (ValueError, KeyError):
                issues.append("invalid row ID in " + tid)
                continue
            if sr in records or row["id"] in mapping:
                raise ValueError("Duplicate binding")
            if sr not in t["rows"]:
                issues.append("unexpected row " + sr)
            mapping[row["id"]] = sr
            records[sr] = (row, fields)
    checked = links = dates = bodies = scalars = hashes = 0
    for tid, t in ledger["tables"].items():
        for sr, expected in t["rows"].items():
            if sr not in records:
                issues.append("missing row " + sr)
                continue
            row, fields = records[sr]
            cells = row["cells"]
            checked += 1
            if cells.get("title") != expected["title"]:
                issues.append("wrong title " + sr)
            if expected["body"]:
                bodies += 1
                if not nonempty(row.get("content")):
                    issues.append("missing body or incomplete readback " + sr)
            for field, value in expected.get("scalars", {}).items():
                f = fields.get(field)
                if not f:
                    continue
                actual = cells.get(f["id"])
                if isinstance(value, list) and isinstance(actual, list):
                    actual, value = sorted(actual), sorted(value)
                if actual != value or isinstance(actual, bool) != isinstance(
                    value, bool
                ):
                    issues.append("value mismatch " + sr + " / " + field)
                else:
                    scalars += 1
            for field, value in expected["dates"].items():
                f = fields.get(field)
                if value:
                    dates += 1
                if not f or (cells.get(f["id"]) or "") != value:
                    issues.append("date mismatch " + sr)
            for field, ids in expected["relations"].items():
                f = fields.get(field)
                if not f:
                    continue
                actual = cells.get(f["id"]) or []
                if ids and (
                    f["type"] != "relation"
                    or f.get("relationPage") != dbmap.get(t["targets"][field])
                ):
                    issues.append("wrong relation target " + sr)
                if not isinstance(actual, list) or sorted(
                    mapping.get(i, "?") for i in actual
                ) != sorted(ids):
                    issues.append("relation mismatch " + sr)
                else:
                    links += len(ids)
    for asset in ledger["assets"]:
        if Path(asset).name not in attachments:
            issues.append("missing file name " + Path(asset).name)
        if files is not None:
            local = files / Path(asset).name
            if not local.is_file() or local.is_symlink() or digest(local) != local.stem:
                issues.append("missing or altered file bytes " + local.name)
            else:
                hashes += 1
    return {
        "structural_match": not issues,
        "checked_scalars": scalars,
        "verified_file_hashes": hashes,
        "checked_rows": checked,
        "linked_references": links,
        "date_values": dates,
        "nonempty_source_bodies": bodies,
        "file_names": len(ledger["assets"]),
        "mismatch_count": len(issues),
        "first_mismatches": issues[:20],
        "source_review_entries": ledger["summary"]["review_entries"],
        "unresolved_source_links": ledger["summary"]["unresolved"],
        "scope": "Review live formulas, paired edits, rich content and access separately. File bytes require --files.",
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("package", type=Path)
    p.add_argument("readback", type=Path)
    p.add_argument(
        "--files",
        type=Path,
        help="Directory containing downloaded Flowplan files under their imported filenames.",
    )
    a = p.parse_args()
    report = verify(a.package, a.readback, a.files)
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["structural_match"] else 1)
