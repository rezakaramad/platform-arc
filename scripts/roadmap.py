#!/usr/bin/env python3
"""Roadmap lifecycle: quarterly review summaries and annual archive rollover."""
from __future__ import annotations

import argparse
import datetime
import sys
from pathlib import Path

import yaml

from validate_records import FRONT_MATTER_RE, ROOT, Record, load_records, load_schemas, read_worktree

OPEN_RFC_STATUSES = ["in-review", "draft", "idea", "deferred"]
TEAM_NAMES = {
    "container-platform": "Container Platform",
    "devex": "DevEx",
    "site-reliability-engineering-sre": "Observability (SRE)",
}


class RoadmapError(Exception):
    pass


def quarter_of(day: datetime.date) -> str:
    return f"{day.year}-Q{(day.month - 1) // 3 + 1}"


def quarter_start(quarter: str) -> datetime.date:
    year, q = quarter.split("-Q")
    return datetime.date(int(year), (int(q) - 1) * 3 + 1, 1)


def previous_quarter_start(quarter: str) -> datetime.date:
    start = quarter_start(quarter)
    return quarter_start(quarter_of(start - datetime.timedelta(days=1)))


def read_roadmap(root: Path) -> tuple[dict, str]:
    match = FRONT_MATTER_RE.match((root / "ROADMAP.md").read_text(encoding="utf-8"))
    if not match:
        raise RoadmapError("ROADMAP.md has no front matter")
    return yaml.safe_load(match.group(1)), match.group(2)


def cell(value: object) -> str:
    return str(value).replace("|", "\\|")


def table(records: list[Record], link) -> list[str]:
    if not records:
        return ["None."]
    rows = ["| ID | Title | Status | Owner | Teams |", "| --- | --- | --- | --- | --- |"]
    for rec in records:
        teams = ", ".join(rec.meta["teams"])
        rows.append(
            f"| [{rec.id}]({link(rec.path)}) | {cell(rec.meta['title'])} | {rec.meta['status']} "
            f"| {rec.meta['owner']} | {teams} |"
        )
    return rows


def review(root: Path, quarter: str, base_url: str) -> str:
    """Render a quarterly review issue body from repository state only."""
    meta, _ = read_roadmap(root)
    records = load_records(read_worktree(root), load_schemas(root), [])

    def link(path: str) -> str:
        return f"{base_url}/{path}"

    open_rfcs = sorted(
        (r for r in records if r.prefix == "RFC" and r.meta["status"] in OPEN_RFC_STATUSES),
        key=lambda r: (OPEN_RFC_STATUSES.index(r.meta["status"]), r.number),
    )
    accepted = [r for r in records if r.prefix in ("DR", "AP") and r.meta["status"] == "accepted"]
    since = previous_quarter_start(quarter)
    new = [r for r in records if datetime.date.fromisoformat(r.meta["created"]) >= since]

    lines = [
        f"Quarterly review of the [{meta['year']} roadmap]({link('ROADMAP.md')}) for **{quarter}**. "
        f"Last reviewed: {meta.get('last_reviewed') or 'never'}.",
        "",
        "Generated from repository state. Items not backed by a linked record or source are **Unknown**; "
        "do not fill them with estimates.",
        "",
        "## Open RFCs",
        "",
        *table(open_rfcs, link),
        "",
        "## Accepted decisions and principles",
        "",
        "Check each is reflected in the roadmap where it implies work.",
        "",
        *table(accepted, link),
        "",
        f"## Records created since {since.isoformat()}",
        "",
        *table(new, link),
        "",
        "## Success measures",
        "",
        "For each measure in ROADMAP.md, add the current value with a link to its source, or `Unknown`.",
        "",
        "## Review checklist",
        "",
        *[f"- [ ] {name}: priorities and initiative status reviewed" for name in TEAM_NAMES.values()],
        "- [ ] Cross-team dependencies reviewed",
        "- [ ] Roadmap update PR opened (sets `last_reviewed`); link it here",
    ]
    return "\n".join(lines) + "\n"


def archive(root: Path) -> dict:
    """Move ROADMAP.md to roadmaps/YYYY.md and start next year's roadmap. Never overwrites an archive."""
    meta, body = read_roadmap(root)
    year = meta["year"]
    target = root / "roadmaps" / f"{year}.md"
    if target.exists():
        raise RoadmapError(f"{target.relative_to(root)} already exists; refusing to overwrite it")
    if meta.get("status") != "active":
        raise RoadmapError("ROADMAP.md is not active")

    archived = {**meta, "status": "archived"}
    front_matter = yaml.safe_dump(archived, sort_keys=False, default_flow_style=False)
    target.write_text(f"---\n{front_matter}---\n{body}", encoding="utf-8")

    template = (root / "templates" / "roadmap-template.md").read_text(encoding="utf-8")
    (root / "ROADMAP.md").write_text(template.replace("{{year}}", str(year + 1)), encoding="utf-8")
    return {"archived": target.relative_to(root).as_posix(), "year": year, "next_year": year + 1}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root")
    sub = parser.add_subparsers(dest="command", required=True)
    rev = sub.add_parser("review", help="print a quarterly review issue body")
    rev.add_argument("--quarter", help="YYYY-QN (default: current quarter, UTC)")
    rev.add_argument("--base-url", required=True, help="URL prefix for file links, e.g. https://github.com/o/r/blob/main")
    sub.add_parser("archive", help="archive ROADMAP.md and start the next year")
    args = parser.parse_args(argv)

    try:
        if args.command == "review":
            quarter = args.quarter or quarter_of(datetime.datetime.now(datetime.timezone.utc).date())
            try:
                quarter_start(quarter)
            except ValueError:
                raise RoadmapError(f"invalid quarter '{quarter}', expected YYYY-QN") from None
            print(review(args.root, quarter, args.base_url.rstrip("/")), end="")
        else:
            info = archive(args.root)
            print(f"archived {info['archived']}; ROADMAP.md is now {info['next_year']}")
    except RoadmapError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
