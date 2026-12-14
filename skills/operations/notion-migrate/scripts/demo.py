"""Generate only fictional data for an importer rehearsal."""
import hashlib, sys, os, uuid
from pathlib import Path
from capture import save


def ident(key):
    return uuid.uuid5(uuid.NAMESPACE_URL, "https://example.invalid/" + str(key)).hex


def prop(kind, value):
    return {"type": kind, kind: value}


def name(v):
    return prop("title", [{"plain_text": v}])


def rel(*ids):
    return prop("relation", [{"id": ident(x)} for x in ids])


def row(i, n, vals, md=""):
    return dict(id=ident(i), properties={"Name": name(n), **vals}, markdown=md)


def table(n, rows, targets):
    schema = {k: {"type": v["type"]} for k, v in rows[0]["properties"].items()}
    for k, x in targets.items():
        schema[k]["relation"] = {"data_source_id": ident(x)}
    return {"id": ident(n), "name": n, "schema": schema, "rows": rows}


def generate(out):
    os.umask(0o077)
    out.mkdir(parents=True)
    (out / "assets").mkdir()
    fake = b"Fictional rehearsal attachment.\n"
    h = hashlib.sha256(fake).hexdigest()
    (out / "assets" / h).write_bytes(fake)
    record = row(
        "p",
        "Example Production",
        {
            "Tasks": rel(*range(146)),
            "Approved": prop("checkbox", True),
            "Checkout": prop("date", {"start": "2026-12-14", "end": "2026-12-17"}),
            "Receipt": prop("files", [{"name": "sample.txt"}]),
            "Total": prop("rollup", {"type": "number", "number": 146}),
        },
        "Location: exterior\n\nSecond paragraph",
    )
    record["files"] = [{"name": "sample.txt", "sha256": h, "field": "Receipt"}]
    tasks = [
        row(
            i,
            "Duplicate" if i < 2 else "Task " + str(i),
            {
                "Project": rel("p"),
                "Parent": rel(0) if i == 1 else rel("missing") if i == 2 else rel(),
                "Priority": prop("select", {"name": "Later"}),
                "Done": prop("checkbox", False),
            },
            f"Checklist for task {i} • café",
        )
        for i in range(146)
    ]
    data = dict(
        format=1,
        tables=[
            table("Projects", [record], {"Tasks": "Tasks"}),
            table("Tasks", tasks, {"Parent": "Tasks", "Project": "Projects"}),
        ],
        pages=[row("page", "Studio handbook", {}, "Fictional **welcome**.")],
    )
    save(out / "snapshot.json", data)


if __name__ == "__main__":
    generate(Path(sys.argv[1]))
