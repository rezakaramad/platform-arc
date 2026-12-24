#!/usr/bin/env python3
"""Create a proposed record from a GitHub intake issue (JSON from the issues API).

Issue text is untrusted: it is only parsed and written into Markdown, never executed.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
import unicodedata
from pathlib import Path

import yaml

from validate_records import FRONT_MATTER_RE, KINDS, ROOT, load_schemas

# label -> (directory, branch prefix)
TYPES = {
    "type:decision": ("decisions", "decision"),
    "type:principle": ("principles", "principle"),
}
TEAMS = ["container-platform", "devex", "site-reliability-engineering-sre"]
OWNERS = TEAMS + ["cross-team"]
TITLE_PREFIX_RE = re.compile(r"^\s*(DR|AP|Roadmap)\s*:\s*", re.I)
REF_RE = re.compile(r"\b(?:AP|DR)-\d{4,}\b")
DISCUSSION_RE = re.compile(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/discussions/\d+")
TAG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
NO_RESPONSE = "_No response_"
MAX_TITLE = 120
MAX_SLUG = 50
MAX_TAGS = 10

# issue form field label -> record section, per ID prefix
FIELD_SECTIONS = {
    "DR": {
        "Context": "Context",
        "Proposed decision": "Decision",
        "Alternatives considered": "Alternatives considered",
        "Consequences": "Consequences",
    },
    "AP": {"Context": "Rationale", "Proposed statement": "Statement", "Implications": "Implications"},
}
FORM_FIELDS = {
    "Owning team",
    "Affected teams",
    "Source proposal",
    "Related records",
    "Context",
    "Proposed decision",
    "Proposed statement",
    "Alternatives considered",
    "Consequences",
    "Implications",
    "Tags",
}


class IntakeError(Exception):
    pass


def clean_title(raw: str) -> str:
    title = TITLE_PREFIX_RE.sub("", raw)
    title = "".join(ch for ch in title if unicodedata.category(ch)[0] != "C")
    title = " ".join(title.split())[:MAX_TITLE].strip()
    if len(title) < 3:
        raise IntakeError("issue title is too short after removing the type prefix")
    return title


def slugify(title: str) -> str:
    ascii_title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_title.lower()).strip("-")
    if len(slug) > MAX_SLUG:
        slug = slug[:MAX_SLUG].rsplit("-", 1)[0]
    return slug or "record"


def parse_form(body: str | None) -> dict[str, str]:
    """Split an issue-form body into {field label: value}; unknown headings stay in the value."""
    fields: dict[str, str] = {}
    current = None
    lines: list[str] = []
    for line in (body or "").replace("\r\n", "\n").split("\n"):
        heading = line[4:].strip() if line.startswith("### ") else None
        if heading in FORM_FIELDS:
            if current:
                fields[current] = "\n".join(lines).strip()
            current, lines = heading, []
        elif current:
            lines.append(line)
    if current:
        fields[current] = "\n".join(lines).strip()
    return {k: ("" if v == NO_RESPONSE else v) for k, v in fields.items()}


def demote_headings(text: str) -> str:
    # Keep user text from creating or shadowing record sections (## headings).
    return re.sub(r"^ {0,3}#{1,2}(?=\s)", "###", text, flags=re.M)


def fill_section(body: str, section: str, text: str) -> str:
    pattern = re.compile(rf"(^## {re.escape(section)}[ \t]*\n)(.*?)(?=^## |\Z)", re.M | re.S)

    def replace(m: re.Match) -> str:
        parts = [p for p in (m.group(2).strip(), text.strip()) if p]
        return f"{m.group(1)}\n" + "\n\n".join(parts) + "\n\n"

    return pattern.sub(replace, body, count=1)


def existing_record(root: Path, number: int) -> Path | None:
    for directory in KINDS:
        for path in (root / directory).glob(f"{number:04d}-*.md"):
            return path
    return None


def existing_ids(root: Path) -> set[str]:
    ids = set()
    for directory, (prefix, _) in KINDS.items():
        for path in (root / directory).glob("*.md"):
            match = re.match(r"^(\d{4,})-", path.name)
            if match:
                ids.add(f"{prefix}-{match.group(1)}")
    return ids


def plan(issue: dict, root: Path) -> dict:
    if "pull_request" in issue:
        raise IntakeError("item is a pull request, not an intake issue")
    if issue.get("state") != "open":
        raise IntakeError("intake issue is not open")
    labels = {label["name"] for label in issue.get("labels", [])}
    if "type:roadmap" in labels:
        raise IntakeError("roadmap initiatives update ROADMAP.md directly; no numbered record is created")
    types = sorted(labels & TYPES.keys())
    if len(types) != 1:
        raise IntakeError("issue must have exactly one of the labels: " + ", ".join(TYPES))
    directory, branch_kind = TYPES[types[0]]
    prefix, schema_name = KINDS[directory]
    number = int(issue["number"])
    title = clean_title(issue.get("title", ""))
    slug = slugify(title)
    existing = existing_record(root, number)
    return {
        "number": number,
        "id": f"{prefix}-{number:04d}",
        "prefix": prefix,
        "schema": schema_name,
        "title": title,
        "path": f"{directory}/{number:04d}-{slug}.md",
        "branch": f"{branch_kind}/{number:04d}-{slug}",
        "branch_prefix": f"{branch_kind}/{number:04d}-",
        "existing": existing.relative_to(root).as_posix() if existing else None,
    }


def render(issue: dict, info: dict, root: Path, today: datetime.date) -> str:
    fields = parse_form(issue.get("body"))
    owner = fields.get("Owning team", "").strip()
    if owner not in OWNERS:
        raise IntakeError(f"owning team must be one of: {', '.join(OWNERS)}")
    checked = re.findall(r"^- \[[xX]\] (\S+)\s*$", fields.get("Affected teams", ""), re.M)
    teams = [t for t in TEAMS if t in checked] or ([owner] if owner in TEAMS else list(TEAMS))
    known = existing_ids(root)
    related = [ref for ref in dict.fromkeys(REF_RE.findall(fields.get("Related records", ""))) if ref in known]
    source = DISCUSSION_RE.search(fields.get("Source proposal", ""))
    tags = [t for t in dict.fromkeys(re.split(r"[,\s]+", fields.get("Tags", "").lower())) if TAG_RE.match(t)]

    meta = {
        "id": info["id"],
        "title": info["title"],
        "status": "proposed",
        "created": today,
        "owner": owner,
        "teams": teams,
        "tags": tags[:MAX_TAGS],
        "source_issue": info["number"],
        "related": related,
        "supersedes": [],
        "superseded_by": [],
    }
    order = load_schemas(root)[info["schema"]]["required"]
    ordered = {k: meta[k] for k in order}
    if source:
        ordered["source_discussion"] = source.group(0)
    front_matter = yaml.safe_dump(ordered, sort_keys=False, allow_unicode=True, default_flow_style=None)

    template = (root / "templates" / f"{info['schema']}-template.md").read_text(encoding="utf-8")
    match = FRONT_MATTER_RE.match(template)
    if not match:
        raise IntakeError(f"template for {info['schema']} has no front matter")
    body = match.group(2).replace("{{number}}", f"{info['number']:04d}").replace("{{title}}", info["title"])
    for field, section in FIELD_SECTIONS[info["prefix"]].items():
        text = fields.get(field, "").strip()
        if text:
            body = fill_section(body, section, demote_headings(text))
    return f"---\n{front_matter}---\n{body}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--issue-json", type=Path, required=True, help="issue JSON from the GitHub REST API")
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root")
    parser.add_argument("--date", type=datetime.date.fromisoformat, help="creation date (default: today, UTC)")
    parser.add_argument("--dry-run", action="store_true", help="print the plan without writing files")
    args = parser.parse_args(argv)

    issue = json.loads(args.issue_json.read_text(encoding="utf-8"))
    try:
        info = plan(issue, args.root)
        if not args.dry_run and not info["existing"]:
            today = args.date or datetime.datetime.now(datetime.timezone.utc).date()
            content = render(issue, info, args.root, today)
            (args.root / info["path"]).write_text(content, encoding="utf-8")
    except IntakeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(info))
    return 0


if __name__ == "__main__":
    sys.exit(main())
