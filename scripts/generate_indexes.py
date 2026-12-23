#!/usr/bin/env python3
"""Regenerate the record index tables in the directory READMEs."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from validate_records import ARCHIVE_RE, FILENAME_RE, KINDS, ROOT, parse_document

BEGIN = "<!-- BEGIN GENERATED INDEX -->"
END = "<!-- END GENERATED INDEX -->"
MARKERS_RE = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END), re.S)

EMPTY = {
    "principles": "_No principles yet._",
    "rfcs": "_No RFCs yet._",
    "decisions": "_No decisions yet._",
    "roadmaps": "_No archived roadmaps yet._",
}


def cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def record_index(directory: Path) -> str:
    rows = []
    for path in sorted(directory.glob("*.md")):
        if not FILENAME_RE.match(path.name):
            continue
        parsed = parse_document(path.name, path.read_text(encoding="utf-8"), [])
        if parsed is None:
            continue
        meta, _ = parsed
        rows.append(
            f"| [{cell(meta.get('id', path.stem))}]({path.name}) | {cell(meta.get('title', ''))} "
            f"| {cell(meta.get('status', ''))} | {cell(meta.get('owner', ''))} | {cell(meta.get('created', ''))} |"
        )
    if not rows:
        return EMPTY[directory.name]
    header = "| ID | Title | Status | Owner | Created |\n| --- | --- | --- | --- | --- |"
    return header + "\n" + "\n".join(rows)


def roadmap_index(directory: Path) -> str:
    years = sorted((p.name for p in directory.glob("*.md") if ARCHIVE_RE.match(p.name)), reverse=True)
    if not years:
        return EMPTY["roadmaps"]
    return "\n".join(f"- [{name[:-3]}]({name})" for name in years)


def render(readme: str, index: str) -> str:
    if not MARKERS_RE.search(readme):
        raise ValueError("generated index markers not found")
    return MARKERS_RE.sub(lambda _: f"{BEGIN}\n{index}\n{END}", readme, count=1)


def generate(root: Path) -> dict[Path, str]:
    """Return {readme path: new content} for every README whose index is out of date."""
    changes = {}
    for name in [*KINDS, "roadmaps"]:
        directory = root / name
        readme = directory / "README.md"
        index = roadmap_index(directory) if name == "roadmaps" else record_index(directory)
        current = readme.read_text(encoding="utf-8")
        updated = render(current, index)
        if updated != current:
            changes[readme] = updated
    return changes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root")
    parser.add_argument("--check", action="store_true", help="fail if indexes are out of date instead of writing")
    args = parser.parse_args(argv)

    changes = generate(args.root)
    if args.check:
        for path in changes:
            print(f"ERROR: {path.relative_to(args.root)} index is out of date; run scripts/generate_indexes.py", file=sys.stderr)
        return 1 if changes else 0
    for path, content in changes.items():
        path.write_text(content, encoding="utf-8")
        print(f"updated {path.relative_to(args.root)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
