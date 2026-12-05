"""Find Open Design package entry files in a local reference checkout."""

import argparse
import json
import os
from pathlib import Path


DEFAULT_LIBRARY = Path.home() / ".local/share/open-design/open-design-v0.27.3"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("system", "template"))
    parser.add_argument("terms", nargs="*", help="Words or an exact package ID")
    args = parser.parse_args()
    root = Path(os.environ.get("OPEN_DESIGN_DIR") or DEFAULT_LIBRARY).expanduser().resolve()
    if args.kind == "system":
        entries = sorted(root.glob("design-systems/*/DESIGN.md"))
    else:
        entries = sorted(root.glob("design-templates/*/SKILL.md"))
    if not entries:
        parser.exit(2, f"No {args.kind} catalog at {root}. See references/catalog.md or set OPEN_DESIGN_DIR.\n")

    terms = " ".join(args.terms).casefold().split()
    matches = []
    for entry in entries:
        slug = entry.parent.name
        if args.kind == "system":
            manifest = entry.with_name("manifest.json")
            data = json.loads(manifest.read_text(encoding="utf-8")) if manifest.is_file() else {}
            metadata = " ".join(str(data.get(key, "")) for key in ("name", "category", "description"))
        else:
            # Search the template's descriptive frontmatter, excluding instructions and examples in the body.
            text = entry.read_text(encoding="utf-8")
            metadata = text[4:].partition("\n---\n")[0] if text.startswith("---\n") else ""
        haystack = f"{slug} {metadata}".casefold()
        if all(term in haystack for term in terms):
            matches.append((slug != "-".join(terms), slug, entry))
    if not matches:
        parser.exit(1, f"No matching {args.kind}. Try a shorter search term.\n")
    for _, slug, entry in sorted(matches):
        print(f"{slug}\t{entry}")


if __name__ == "__main__":
    main()
