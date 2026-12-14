"""Build a private, deterministic Notion-style archive and a separate ID ledger."""
import argparse, csv, hashlib, html, io, json, os, posixpath, re, zipfile
from pathlib import Path
from urllib.parse import quote, urlsplit
from capture import uid, save


def text(v):
    if v is None:
        return ""
    if isinstance(v, str):
        return v
    return json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def scalar(p):
    k = p["type"]
    v = p.get(k)
    if k in ("title", "rich_text"):
        return "".join(a.get("plain_text", "") for a in v or [])
    if k in ("select", "status"):
        return (v or {}).get("name", "")
    if k == "multi_select":
        return ", ".join(i["name"] for i in v)
    if k == "files":
        return ", ".join(i["name"] for i in v)
    if k == "people":
        return ", ".join(a.get("name") or a.get("id", "") for a in v)
    if k in ("formula", "rollup") and v:
        return text(v.get(v["type"], v))
    if k in ("created_by", "last_edited_by") and v:
        return v.get("name") or v["id"]
    return text(v)


def title(row):
    return next(
        (scalar(p) for p in row["properties"].values() if p["type"] == "title"), ""
    )


def clean(s):
    v = re.sub(r'[\\/:*?"<>|#%\x00-\x1f]+', " ", s)
    return (
        (" ".join(v.split()).strip(" .") or "Untitled")
        .encode()[:150]
        .decode(errors="ignore")
        .strip()
    )


def unique(name, ident, seen):
    value = clean(name)
    if value.casefold() in seen:
        value += " - " + ident[:12]
    if value.casefold() in seen:
        raise ValueError("Ambiguous generated name")
    seen.add(value.casefold())
    return value


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(262144), b""):
            h.update(chunk)
    return h.hexdigest()


def prepare(source, out, target):
    os.umask(0o077)
    data = json.loads((source / "snapshot.json").read_text())
    if data["format"] != 1:
        raise ValueError("Unexpected snapshot format")
    issues = []

    def issue(code, **meta):
        issues.append(dict(issue=code, **meta))

    record_table = {}
    tables = {}
    paths = {}
    names = {}
    assets = {}
    contents = {}
    rootnames = set()
    for table in data["tables"]:
        sid = uid(table["id"])
        if sid in tables:
            raise ValueError("Duplicate table")
        name = unique(table["name"], sid, rootnames)
        base = name + " " + sid
        tables[sid] = dict(name=name, rows={}, fields={}, targets={})
        table["base"] = base
        seen = set()
        if not table["rows"]:
            issue("empty table needs manual schema check", table=sid)
        for r in table["rows"]:
            rid = uid(r["id"])
            if rid in paths:
                raise ValueError("Duplicate record ID")
            record_table[rid] = sid
            names[rid] = unique(title(r), rid, seen)
            if names[rid] != title(r):
                issue("title normalized or disambiguated", row=rid)
            paths[rid] = base + "/" + names[rid] + " " + rid + ".md"
    standalone = {}
    for r in data.get("pages", []):
        rid = uid(r["id"])
        if rid in paths:
            raise ValueError("Duplicate page ID")
        names[rid] = unique(title(r), rid, rootnames)
        paths[rid] = names[rid] + " " + rid + ".md"
        standalone[rid] = names[rid]
        if (r.get("parent") or {}).get("type") in (
            "page_id",
            "block_id",
            "data_source_id",
        ):
            issue("standalone page needs hierarchy review", row=rid)
    if not tables and not standalone:
        raise ValueError("Empty capture")

    def body(r):
        rid = uid(r["id"])
        md = r["markdown"]
        for msg in r.get("review", []):
            issue(msg, row=rid)
        links = []
        for file in r.get("files", []):
            label = re.sub(r"[\[\]\r\n]", " ", file["name"])
            h = file.get("sha256")
            if h:
                if not re.fullmatch("[0-9a-f]{64}", h):
                    raise ValueError("Bad file identifier")
                src = source / "assets" / h
                if src.is_symlink() or not src.is_file() or digest(src) != h:
                    raise ValueError("Missing or changed file bytes")
                ext = Path(file["name"]).suffix.lower()
                if (
                    not re.fullmatch(r"\.[a-z0-9]{1,9}", ext)
                    or (target == "nootion" and ext in (".txt", ".docx", ".markdown"))
                    or ext
                    in (
                        ".html",
                        ".htm",
                        ".csv",
                        ".md",
                        ".drawio",
                        ".excalidraw",
                        ".zip",
                        ".js",
                        ".exe",
                        ".sh",
                        ".svg",
                    )
                ):
                    ext = ".bin"
                    issue("file given neutral extension", row=rid)
                location = "assets/" + h + ext
                assets[location] = src
                url = posixpath.relpath(location, posixpath.dirname(paths[rid]) or ".")
                if "asset:" + h in md:
                    md = md.replace("asset:" + h, url)
                elif file.get("field") is None:
                    links.append(f"[{label}]({url})")
            else:
                url = file["url"]
                if urlsplit(url).scheme != "https":
                    issue("unsupported external file URL", row=rid)
                    continue
                url = quote(url, safe=":/?&=%.-_")
            if file.get("field") is not None:
                links.append(f"[{label}]({url})")
        if links:
            md += "\n\n" + "\n\n".join(links)
        if re.search(
            r"(?i)(?:x-amz-signature=|x-amz-credential=|AWSAccessKeyId=|asset:[a-f0-9]{64})",
            md,
        ):
            raise ValueError("Unresolved or sensitive attachment URL")
        # The ZIP reader strips heading and leading property-looking lines.
        prefix = (
            f"\n\n[nm-{rid}]:#\n\n"
            if target == "flowplan" and re.match(r"^[^:\n]{1,100}: ", md.lstrip())
            else "\n\n"
        )
        contents[paths[rid]] = "# " + names[rid] + prefix + md + "\n"

    for r in data.get("pages", []):
        body(r)
    for table in data["tables"]:
        sid = uid(table["id"])
        manifest = tables[sid]
        schema = table["schema"]
        titlekeys = [k for k, v in schema.items() if v["type"] == "title"]
        if len(titlekeys) != 1:
            raise ValueError("Need one title field")
        columns = []

        def add(label, kind, original=None, part=None):
            label = " ".join(label.split()) or "Untitled field"
            if len(label) > 100 or label.casefold() in {
                x[0].casefold() for x in columns
            }:
                raise ValueError(
                    "Duplicate or oversize field name. Resolve the schema conflict before packaging."
                )
            columns.append((label, kind, original, part))
            manifest["fields"][label] = kind
            return label

        add(titlekeys[0] or "Name", "title", titlekeys[0])
        add("Notion source ID", "rich_text")
        for key, spec in schema.items():
            k = spec["type"]
            if k == "title":
                continue
            kind = (
                k
                if k
                in (
                    "relation",
                    "checkbox",
                    "date",
                    "select",
                    "number",
                    "status",
                    "multi_select",
                    "email",
                    "phone_number",
                    "url",
                )
                else "rich_text"
            )
            if k in (
                "formula",
                "rollup",
                "people",
                "created_by",
                "last_edited_by",
                "files",
            ):
                issue(k + " requires review", table=sid, field=key)
            if k == "relation":
                dest = spec.get("relation", {}).get("data_source_id")

                if target == "nootion":
                    kind = "rich_text"
            if k == "multi_select" and any(
                "," in opt["name"] for opt in spec.get(k, {}).get("options", [])
            ):
                kind = "rich_text"
                issue("multi-select has commas", table=sid, field=key)
            output_label = add(key, kind, key)
            if k == "relation":
                manifest["targets"][output_label] = uid(dest) if dest else None
                if spec.get("relation", {}).get("type") == "dual_property":
                    issue("two-way sync requires review", table=sid, field=output_label)
            if output_label != key:
                issue(
                    "field label normalized", table=sid, field=key, output=output_label
                )
            if k == "date" and any(
                (r["properties"][key].get("date") or {}).get("end")
                for r in table["rows"]
            ):
                add(key + " (end)", "date", key, "end")
            if k == "date" and any(
                any("T" in (v or "") for v in [dt.get("start"), dt.get("end")])
                or dt.get("time_zone")
                for r in table["rows"]
                for dt in [r["properties"][key].get("date") or {}]
            ):
                add(key + " (source time)", "rich_text", key, "raw")
                issue("check timestamp zone and precision", table=sid, field=key)
        if len(columns) > 80:
            raise ValueError("Too many columns for a safe import")
        stream = io.StringIO(newline="")
        writer = csv.writer(stream)
        writer.writerow([x[0] for x in columns])
        populated = set()
        for r in table["rows"]:
            rid = uid(r["id"])
            props = r["properties"]
            if set(props) != set(schema):
                raise ValueError("Schema mismatch for " + rid)
            rec = {
                "title": names[rid],
                "relations": {},
                "dates": {},
                "scalars": {},
                "body": bool(r["markdown"].strip()),
            }
            manifest["rows"][rid] = rec
            body(r)
            vals = []
            for label, kind, key, part in columns:
                if key is None:
                    v = rid
                else:
                    p = props[key]
                    k = p["type"]
                    if k != schema[key]["type"]:
                        raise ValueError("Changed property type")
                    if k == "title":
                        v = names[rid]
                    elif k == "date":
                        dt = p["date"] or {}
                        if part == "raw":
                            v = text(dt) if dt else ""
                        else:
                            v = dt.get(part or "start") or ""
                            rec["dates"][label] = v[:16]
                    elif k == "relation":
                        if p.get("has_more"):
                            raise ValueError("Incomplete relation on " + rid)
                        ids = []
                        for item in p[k]:
                            ref = uid(item["id"])
                            owner = record_table.get(ref)
                            expected = manifest["targets"][label]
                            if not owner:
                                issue(
                                    "target outside capture",
                                    row=rid,
                                    field=key,
                                    target=ref,
                                )
                                continue
                            if expected and expected != owner:
                                raise ValueError("Wrong destination for " + rid)
                            manifest["targets"][label] = owner
                            ids.append(ref)
                        if len(ids) != len(set(ids)):
                            raise ValueError("Duplicate link")
                        if ids:
                            populated.add(label)
                        rec["relations"][label] = ids
                        v = (
                            ", ".join(
                                "ref-" + i[:12] + " (https://www.notion.so/" + i + ")"
                                for i in ids
                            )
                            if target == "flowplan"
                            else ", ".join(ids)
                        )
                    else:
                        v = scalar(p)
                if kind in (
                    "checkbox",
                    "number",
                    "select",
                    "status",
                    "multi_select",
                    "url",
                    "email",
                    "phone_number",
                ):
                    rec["scalars"][label] = (
                        p[k]
                        if kind in ("number", "checkbox")
                        else (
                            [x["name"] for x in p[k]]
                            if kind == "multi_select"
                            else v or None
                        )
                    )
                if kind in ("select", "status", "email", "url", "phone_number") and len(
                    v
                ) > {"url": 2000, "phone_number": 100}.get(kind, 500):
                    raise ValueError(
                        "Oversize property. Preserve it as text before import. Row "
                        + rid
                    )
                if len(v) > 10000 and kind != "relation":
                    raise ValueError(
                        "Long cell must be moved to page body before import. Row " + rid
                    )
                if re.search(r"(?i)x-amz-(?:signature|credential)=", v):
                    raise ValueError("Expiring link in cell")
                vals.append(v)
            writer.writerow(vals)
        for key in manifest["targets"]:
            if key not in populated:
                issue("empty relation requires binding", table=sid, field=key)
        base = table["base"]
        contents[base + ".csv"] = stream.getvalue()
        if target == "flowplan":
            head = "".join(
                '<th><svg class="types'
                + "".join(w.capitalize() for w in k.split("_"))
                + '"></svg>'
                + html.escape(label)
                + "</th>"
                for label, k, _, _ in columns
            )
            contents[base + ".html"] = (
                '<html><body><table class="collection-content"><thead><tr>'
                + head
                + "</tr></thead></table></body></html>"
            )
    if len(contents) > 10000 or len(assets) > 20000:
        raise ValueError("Split the capture into smaller batches")
    out.mkdir(parents=True, exist_ok=False)
    dest = out / (target + ".zip")
    with zipfile.ZipFile(dest, "x") as z:
        for key in sorted(contents.keys() | assets.keys()):
            info = zipfile.ZipInfo(key)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o600 << 16
            if key in contents:
                z.writestr(info, contents[key].encode())
            else:
                with z.open(info, "w") as f, assets[key].open("rb") as src:
                    for chunk in iter(lambda: src.read(262144), b""):
                        f.write(chunk)
    totals = dict(
        tables=len(tables),
        rows=len(record_table),
        pages=len(standalone),
        files=len(assets),
        links=sum(
            len(ids)
            for t in tables.values()
            for r in t["rows"].values()
            for ids in r["relations"].values()
        ),
        unresolved=sum(i["issue"] == "target outside capture" for i in issues),
        review_entries=len(issues),
    )
    save(
        out / "ledger.json",
        dict(
            target=target,
            archive_sha256=digest(dest),
            summary=totals,
            tables=tables,
            pages=standalone,
            page_bodies=[
                uid(r["id"]) for r in data.get("pages", []) if r["markdown"].strip()
            ],
            assets=sorted(assets),
            review=issues,
        ),
    )
    return totals


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("snapshot_dir", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--target", choices=["nootion", "flowplan"], default="flowplan")
    a = p.parse_args()
    print(json.dumps(prepare(a.snapshot_dir, a.out, a.target)))
    print("Local package only. Review ledger.json before any upload.")
