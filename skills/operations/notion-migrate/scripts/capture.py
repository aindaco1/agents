"""Read selected Notion sources into a private directory. Python 3.10+, stdlib."""
import argparse, hashlib, json, os, re, time, uuid
from pathlib import Path
from urllib import request, error, parse


def uid(s):
    return uuid.UUID(str(s).removeprefix("collection://")).hex


def save(p, value):
    temp = p.with_suffix(".partial")
    with temp.open("w", encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False, allow_nan=False, indent=2)
    temp.replace(p)


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None


opener = request.build_opener(NoRedirect)
last = 0


def api(route, payload=None):
    global last
    # This version includes full table properties by default, unlike 2026-12-01.
    if payload is not None and not re.fullmatch(
        r"data_sources/[0-9a-f]{32}/query", route
    ):
        raise ValueError("Only data-source queries accept POST")
    headers = {
        "Notion-Version": "2026-03-11",
        "Authorization": "Bearer " + os.environ["NOTION_TOKEN"],
        "Content-Type": "application/json",
    }
    req = request.Request(
        "https://api.notion.com/v1/" + route,
        None if payload is None else json.dumps(payload).encode(),
        headers,
    )
    for attempt in range(5):
        time.sleep(max(0, last + 0.36 - time.monotonic()))
        last = time.monotonic()
        try:
            with opener.open(req, timeout=60) as r:
                return json.load(r)
        except error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == 4:
                raise RuntimeError(
                    f'Notion HTTP {e.code} for {route.split("?")[0]}'
                ) from None
            delay = max(2**attempt, float(e.headers.get("Retry-After", "0")))
            if delay > 120:
                raise RuntimeError("Rate limit. Resume later.") from None
        except (OSError, TimeoutError):
            if attempt == 4:
                raise RuntimeError("Notion request timed out. Resume later.") from None
            delay = 2**attempt
        time.sleep(delay)


def items(route, post=False):
    seen = set()
    args = {"page_size": 100}
    while True:
        page = api(route, args) if post else api(route + "?" + parse.urlencode(args))
        if (page.get("request_status") or {}).get("type") == "incomplete" or page.get(
            "incomplete_reason"
        ):
            raise ValueError("Incomplete Notion query. Split the source.")
        yield from page["results"]
        if not page["has_more"]:
            break
        token = page["next_cursor"]
        if not token or token in seen:
            raise ValueError("Invalid pagination cursor")
        seen.add(token)
        args["start_cursor"] = token


def property_items(page, p):
    pid = parse.quote(parse.unquote(p["id"]), safe="")
    return items(f"pages/{page}/properties/{pid}")


def download(url, name, out):
    u = parse.urlsplit(url)
    if (
        u.scheme != "https"
        or u.username
        or u.password
        or u.port not in (None, 443)
        or not re.fullmatch(
            r"(?:[\w-]+\.)*(?:notion\.so|notionusercontent\.com|notion-static\.com|(?:[\w-]+\.)?s3(?:[.-][\w-]+)?\.amazonaws\.com)",
            u.hostname or "",
        )
    ):
        raise ValueError("Unexpected file host. Inspect privately before retrying.")
    h = hashlib.sha256()
    tmp = out / "assets" / ".transfer"
    try:
        # No Notion bearer token or redirects for file downloads.
        with opener.open(url, timeout=90) as r, tmp.open("wb") as f:
            for chunk in iter(lambda: r.read(256 * 1024), b""):
                h.update(chunk)
                f.write(chunk)
            if (
                r.getheader("Content-Length")
                and int(r.getheader("Content-Length")) != f.tell()
            ):
                raise OSError("incomplete download")
        ident = h.hexdigest()
        tmp.replace(tmp.with_name(ident))
        return {"name": name, "sha256": ident}
    except (OSError, ValueError):
        raise RuntimeError(
            "File download incomplete. Refresh the page on resume."
        ) from None
    finally:
        tmp.unlink(missing_ok=True)


def read_page(src, out):
    page = uid(src["id"])
    if src.get("in_trash") or src.get("archived"):
        raise ValueError("Source in trash")
    props = src["properties"]
    files = []
    notices = []
    for name, p in props.items():
        k = p["type"]
        if k == "relation" and p.get("has_more"):
            p[k] = [x[k] for x in property_items(page, p)]
            p["has_more"] = False
        if k in ("title", "people", "rich_text") and len(p.get(k, [])) >= 25:
            p[k] = [x[k] for x in property_items(page, p)]
        if k == "rollup" and (
            (p.get(k) or {}).get("type") in ("incomplete", "unsupported")
            or p.get("has_more")
        ):
            notices.append("Partial rollup. Recompute and compare against Notion.")
        if k == "files":
            for item in p[k]:
                if item["type"] == "file":
                    copy = download(item["file"]["url"], item["name"], out)
                    files.append(dict(copy, field=name))
                    item["file"] = {"sha256": copy["sha256"]}
                elif item["type"] == "external":
                    notices.append("External file link, no local copy")
                    files.append(
                        {
                            "name": item["name"],
                            "url": item["external"]["url"],
                            "field": name,
                        }
                    )
                else:
                    notices.append("File type requires manual review")
    data = api(f"pages/{page}/markdown")
    if data.get("truncated") or data.get("unknown_block_ids"):
        raise ValueError(
            f"Incomplete body for {page}. Inspect omitted blocks and permissions."
        )
    md = data["markdown"]
    # Copy expiring hosted URLs embedded in Markdown. Never crawl external hyperlinks.
    for url in sorted(set(re.findall(r'https://[^\s<>"\x27()]+', md))):
        if not re.search(
            r"(?i)(?:X-Amz-Signature|AWSAccessKeyId|X-Amz-Credential)=", url
        ):
            continue
        asset = download(url, parse.unquote(Path(parse.urlsplit(url).path).name), out)
        files.append(dict(asset, field=None))
        md = md.replace(url, "asset:" + asset["sha256"])
    if re.search(
        r"(?i)<(?:database|page|unknown|synced_block|meeting-notes|file|audio|video|pdf|image|mention|table|columns)\b|notion-file-block://",
        md,
    ):
        notices.append("Check rich blocks, nested pages, embeds or mentions")
    if re.search(r"(?i)https?://[^\s/]*(?:notion\.so|notion\.com|notion\.site)/", md):
        notices.append("Check internal page links")
    for k in ("cover", "icon"):
        if (src.get(k) or {}).get("type") == "file":
            notices.append(k + " is not in the ZIP")
    return dict(
        id=page,
        properties=props,
        markdown=md,
        files=files,
        review=notices,
        edited=src.get("last_edited_time"),
        parent=src.get("parent"),
    )


def validate_scope(scope):
    """Check all selections before any network call. A missing only means all rows."""
    if not isinstance(scope, dict) or set(scope) - {
        "tables",
        "pages",
        "baseline",
        "note",
    }:
        raise ValueError("Unexpected scope field. Use tables and pages.")
    tables, pages = scope.get("tables", []), scope.get("pages", [])
    if not isinstance(tables, list) or not isinstance(pages, list):
        raise ValueError("Expected lists of tables and pages.")
    if not tables and not pages:
        raise ValueError("Empty scope")
    seen = set()
    for table in tables:
        if not isinstance(table, dict) or set(table) - {"name", "id", "only"}:
            raise ValueError("Unexpected table field. Use only for selected row IDs.")
        if not isinstance(table.get("name"), str) or not table["name"].strip():
            raise ValueError("Each table needs a name.")
        sid = uid(table.get("id"))
        if sid in seen:
            raise ValueError("Duplicate table in scope")
        seen.add(sid)
        if "only" in table:
            selected = table["only"]
            if not isinstance(selected, list) or not selected:
                raise ValueError("Expected a nonempty list of selected row IDs.")
            for key in selected:
                uid(key)
    for key in pages:
        uid(key)


def capture(scope, out, resume=False):
    validate_scope(scope)
    os.umask(0o077)
    out.mkdir(parents=True, exist_ok=resume)
    cfg = out / "scope.json"
    if resume:
        if json.loads(cfg.read_text()) != scope:
            raise ValueError("Scope changed. Use a fresh directory.")
        if (out / "snapshot.json").exists():
            raise ValueError("Already complete. Use a fresh directory for new data.")
    else:
        save(cfg, scope)
    for sub in ["cache", "assets"]:
        (out / sub).mkdir(exist_ok=True)
    seen = set()

    def fetch(p):
        key = uid(p["id"])
        if key in seen:
            raise ValueError("Duplicate page in capture scope")
        seen.add(key)
        path = out / "cache" / (key + ".json")
        if path.exists():
            row = json.loads(path.read_text())
            if (
                row.get("edited")
                and row.get("edited") == p.get("last_edited_time")
                and row["id"] == key
            ):
                return row
        row = read_page(p, out)
        save(path, row)
        if len(seen) % 100 == 0:
            print(f"{len(seen)} pages processed", flush=True)
        return row

    tables = []
    for cfg in scope.get("tables", []):
        sid = uid(cfg["id"])
        schema = api("data_sources/" + sid)
        if uid(schema["id"]) != sid:
            raise ValueError("Unexpected data source")
        if "only" in cfg:
            pages = (api("pages/" + uid(key)) for key in cfg["only"])
        else:
            pages = items(f"data_sources/{sid}/query", True)
        rows = []
        for p in pages:
            if uid(p["parent"]["data_source_id"]) != sid:
                raise ValueError("Row belongs to another data source")
            if set(schema["properties"]) - set(p["properties"]):
                raise ValueError("Missing properties. Check access or schema drift.")
            rows.append(fetch(p))
        if len(rows) >= 10000:
            raise ValueError(
                "Check Notion query cap. Split the table before proceeding."
            )
        tables.append(
            dict(name=cfg["name"], id=sid, schema=schema["properties"], rows=rows)
        )
    pages = [fetch(api("pages/" + uid(p))) for p in scope.get("pages", [])]
    save(out / "snapshot.json", dict(format=1, tables=tables, pages=pages))
    print(
        f"Local snapshot complete. {len(tables)} tables and {len(seen)} pages including records."
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("scope", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--resume", action="store_true")
    a = p.parse_args()
    if not os.environ.get("NOTION_TOKEN"):
        p.error("Set NOTION_TOKEN in a private environment")
    try:
        capture(json.loads(a.scope.read_text()), a.out, a.resume)
    except Exception as e:
        raise SystemExit(f"Capture stopped. {type(e).__name__}: {e}") from None
