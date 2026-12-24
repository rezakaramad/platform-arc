#!/usr/bin/env python3
"""Validate Platform ARC records: principles, RFCs, decisions and roadmaps."""
from __future__ import annotations

import argparse
import datetime
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parent.parent

# directory -> (ID prefix, schema name)
KINDS = {
    "principles": ("AP", "principle"),
    "rfcs": ("RFC", "rfc"),
    "decisions": ("DR", "decision"),
}

REQUIRED_SECTIONS = {
    "AP": ["Statement", "Rationale", "Implications", "Approval"],
    "RFC": [
        "Summary",
        "Motivation",
        "Proposal",
        "Alternatives considered",
        "Impact on teams",
        "Risks and mitigations",
        "Open questions",
        "Resolution",
    ],
    "DR": ["Context", "Decision", "Alternatives considered", "Consequences", "Approval"],
}
ROADMAP_SECTIONS = [
    "Container Platform",
    "DevEx",
    "Observability (SRE)",
    "Cross-team initiatives",
    "Dependencies",
    "Success measures",
    "Annual review",
]

INITIAL_STATUS = {"AP": "proposed", "RFC": "idea", "DR": "proposed"}
_DECISION_FLOW = {"proposed": {"accepted", "rejected"}, "accepted": {"superseded", "deprecated"}}
TRANSITIONS = {
    "RFC": {
        "idea": {"draft"},
        "draft": {"in-review"},
        "in-review": {"accepted", "rejected", "deferred"},
        "deferred": {"draft"},
    },
    "DR": _DECISION_FLOW,
    "AP": _DECISION_FLOW,
}
RESOLVED_STATUSES = {
    "RFC": {"accepted", "rejected", "deferred"},
    "DR": {"accepted", "rejected", "superseded", "deprecated"},
    "AP": {"accepted", "rejected", "superseded", "deprecated"},
}
RESOLUTION_SECTION = {"RFC": "Resolution", "DR": "Approval", "AP": "Approval"}
PENDING = "_Pending._"

PROTECTED_STATUSES = {"accepted", "superseded", "deprecated"}
PROTECTED_SECTIONS = {
    "DR": ["Context", "Decision", "Alternatives considered", "Consequences"],
    "AP": ["Statement", "Rationale", "Implications"],
}

FILENAME_RE = re.compile(r"^(\d{4,})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
ARCHIVE_RE = re.compile(r"^(\d{4})\.md$")
FRONT_MATTER_RE = re.compile(r"\A---\n(.*?)\n---\n(.*)\Z", re.S)
HEADING_RE = re.compile(r"^## +(.+?)[ \t]*$", re.M)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)


@dataclass
class Record:
    path: str
    prefix: str
    number: int
    meta: dict
    sections: dict[str, str]

    @property
    def id(self) -> str:
        return self.meta.get("id", "")


def is_tracked(path: str) -> bool:
    parts = path.split("/")
    if path == "ROADMAP.md":
        return True
    if len(parts) >= 2 and (parts[0] in KINDS or parts[0] == "roadmaps"):
        return path.endswith(".md") and parts[-1] != "README.md"
    return False


def load_schemas(root: Path) -> dict[str, dict]:
    names = [schema for _, schema in KINDS.values()] + ["roadmap"]
    return {n: json.loads((root / "schemas" / f"{n}.schema.json").read_text()) for n in names}


def parse_document(path: str, text: str, errors: list[str]) -> tuple[dict, dict[str, str]] | None:
    match = FRONT_MATTER_RE.match(text.replace("\r\n", "\n"))
    if not match:
        errors.append(f"{path}: missing or malformed YAML front matter")
        return None
    try:
        meta = yaml.safe_load(match.group(1))
    except yaml.YAMLError as exc:
        errors.append(f"{path}: invalid YAML front matter: {exc}")
        return None
    if not isinstance(meta, dict):
        errors.append(f"{path}: front matter must be a mapping")
        return None
    # YAML parses bare dates; schemas expect ISO strings.
    meta = {k: v.isoformat() if isinstance(v, datetime.date) else v for k, v in meta.items()}
    parts = HEADING_RE.split(match.group(2))
    sections = {parts[i].strip(): parts[i + 1] for i in range(1, len(parts), 2)}
    return meta, sections


def schema_errors(path: str, meta: dict, schema: dict) -> list[str]:
    validator = jsonschema.Draft202012Validator(schema)
    out = []
    for err in sorted(validator.iter_errors(meta), key=lambda e: list(e.absolute_path)):
        where = ".".join(str(p) for p in err.absolute_path) or "front matter"
        out.append(f"{path}: {where}: {err.message}")
    return out


def section_text(content: str) -> str:
    return COMMENT_RE.sub("", content).strip()


def normalized(content: str) -> str:
    return " ".join(section_text(content).split())


def load_records(files: dict[str, str], schemas: dict[str, dict], errors: list[str]) -> list[Record]:
    records = []
    for path in sorted(files):
        directory, name = path.split("/", 1) if "/" in path else ("", path)
        if directory not in KINDS:
            continue
        prefix, schema_name = KINDS[directory]
        match = FILENAME_RE.match(name)
        if not match:
            errors.append(f"{path}: filename must match NNNN-kebab-case-slug.md")
            continue
        parsed = parse_document(path, files[path], errors)
        if parsed is None:
            continue
        meta, sections = parsed
        problems = schema_errors(path, meta, schemas[schema_name])
        errors.extend(problems)
        if problems:
            continue
        number = int(match.group(1))
        record = Record(path, prefix, number, meta, sections)
        if record.id != f"{prefix}-{match.group(1)}":
            errors.append(f"{path}: id {record.id} does not match path (expected {prefix}-{match.group(1)})")
        if meta["source_issue"] != number:
            errors.append(f"{path}: source_issue {meta['source_issue']} must equal record number {number}")
        for section in REQUIRED_SECTIONS[prefix]:
            if section not in sections:
                errors.append(f"{path}: missing required section '## {section}'")
        resolution = RESOLUTION_SECTION[prefix]
        if meta["status"] in RESOLVED_STATUSES[prefix] and resolution in sections:
            text = section_text(sections[resolution])
            if not text or PENDING in text:
                errors.append(
                    f"{path}: status '{meta['status']}' requires a completed '## {resolution}' section "
                    "documenting the human decision"
                )
        if meta["status"] == "superseded" and not meta.get("superseded_by"):
            errors.append(f"{path}: superseded records must list superseded_by")
        records.append(record)
    return records


def check_cross_references(records: list[Record], errors: list[str]) -> None:
    by_number: dict[int, list[Record]] = {}
    for rec in records:
        by_number.setdefault(rec.number, []).append(rec)
    for number, recs in sorted(by_number.items()):
        if len(recs) > 1:
            paths = ", ".join(r.path for r in recs)
            errors.append(f"duplicate record number / source issue {number}: {paths}")

    by_id = {rec.id: rec for rec in records}
    for rec in records:
        for field in ("related", "supersedes", "superseded_by"):
            for ref in rec.meta.get(field, []):
                if ref == rec.id:
                    errors.append(f"{rec.path}: {field} must not reference itself")
                elif ref not in by_id:
                    errors.append(f"{rec.path}: {field} references unknown record {ref}")
        for ref in rec.meta.get("supersedes", []):
            target = by_id.get(ref)
            if target and rec.id not in target.meta.get("superseded_by", []):
                errors.append(f"{rec.path}: supersedes {ref}, but {target.path} does not list {rec.id} in superseded_by")
        for ref in rec.meta.get("superseded_by", []):
            target = by_id.get(ref)
            if target and rec.id not in target.meta.get("supersedes", []):
                errors.append(f"{rec.path}: superseded_by {ref}, but {target.path} does not list {rec.id} in supersedes")


def check_roadmaps(files: dict[str, str], schema: dict, errors: list[str]) -> None:
    archived_years = set()
    for path in sorted(p for p in files if p.startswith("roadmaps/")):
        name = path.split("/", 1)[1]
        match = ARCHIVE_RE.match(name)
        if not match:
            errors.append(f"{path}: archived roadmaps must be named YYYY.md")
            continue
        parsed = parse_document(path, files[path], errors)
        if parsed is None:
            continue
        meta, _ = parsed
        problems = schema_errors(path, meta, schema)
        errors.extend(problems)
        if problems:
            continue
        if meta["status"] != "archived":
            errors.append(f"{path}: archived roadmap must have status 'archived'")
        if meta["year"] != int(match.group(1)):
            errors.append(f"{path}: year {meta['year']} does not match filename")
        archived_years.add(meta["year"])

    if "ROADMAP.md" not in files:
        errors.append("ROADMAP.md: missing current annual roadmap")
        return
    parsed = parse_document("ROADMAP.md", files["ROADMAP.md"], errors)
    if parsed is None:
        return
    meta, sections = parsed
    problems = schema_errors("ROADMAP.md", meta, schema)
    errors.extend(problems)
    if problems:
        return
    if meta["status"] != "active":
        errors.append("ROADMAP.md: current roadmap must have status 'active'")
    if meta["year"] in archived_years:
        errors.append(f"ROADMAP.md: year {meta['year']} is already archived under roadmaps/")
    for section in ROADMAP_SECTIONS:
        if section not in sections:
            errors.append(f"ROADMAP.md: missing required section '## {section}'")


def check_against_base(
    head: list[Record],
    base_files: dict[str, str],
    files: dict[str, str],
    schemas: dict[str, dict],
    errors: list[str],
    allow_corrections: bool = False,
) -> None:
    # Base content is trusted history; its own errors are not reported here.
    base = {rec.id: rec for rec in load_records(base_files, schemas, [])}
    head_by_id = {rec.id: rec for rec in head}
    for rec_id, old in sorted(base.items()):
        if rec_id not in head_by_id:
            errors.append(f"{old.path}: record {rec_id} was removed or renamed; records are never deleted")
    for rec in head:
        status = rec.meta["status"]
        old = base.get(rec.id)
        if old is None:
            if status != INITIAL_STATUS[rec.prefix]:
                errors.append(f"{rec.path}: new {rec.prefix} records must start as '{INITIAL_STATUS[rec.prefix]}', got '{status}'")
            continue
        if old.path != rec.path:
            errors.append(f"{rec.path}: record {rec.id} moved from {old.path}; paths are stable")
        old_status = old.meta["status"]
        if status != old_status and status not in TRANSITIONS[rec.prefix].get(old_status, set()):
            errors.append(f"{rec.path}: status transition '{old_status}' -> '{status}' is not allowed")
        if old_status in PROTECTED_STATUSES and not allow_corrections:
            for section in PROTECTED_SECTIONS.get(rec.prefix, []):
                if normalized(old.sections.get(section, "")) != normalized(rec.sections.get(section, "")):
                    errors.append(
                        f"{rec.path}: '## {section}' of {old_status} {rec.id} must not change; "
                        "supersede it with a new record, or label the PR 'correction' for a reviewed fix"
                    )
    for path, text in sorted(base_files.items()):
        if path.startswith("roadmaps/") and files.get(path) != text:
            errors.append(f"{path}: archived roadmaps are immutable")


def validate(
    files: dict[str, str],
    schemas: dict[str, dict],
    base_files: dict[str, str] | None = None,
    allow_corrections: bool = False,
) -> list[str]:
    errors: list[str] = []
    files = {p: t for p, t in files.items() if is_tracked(p)}
    records = load_records(files, schemas, errors)
    check_cross_references(records, errors)
    check_roadmaps(files, schemas["roadmap"], errors)
    if base_files is not None:
        base_files = {p: t for p, t in base_files.items() if is_tracked(p)}
        check_against_base(records, base_files, files, schemas, errors, allow_corrections)
    return errors


def read_worktree(root: Path) -> dict[str, str]:
    files = {}
    for path in root.rglob("*.md"):
        rel = path.relative_to(root).as_posix()
        if is_tracked(rel):
            files[rel] = path.read_text(encoding="utf-8")
    return files


def read_git_ref(root: Path, ref: str) -> dict[str, str]:
    if ref.startswith("-"):
        raise ValueError(f"invalid git ref: {ref}")

    def git(*args: str) -> str:
        return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True).stdout

    names = git("ls-tree", "-r", "--name-only", ref, "--").splitlines()
    return {name: git("show", f"{ref}:{name}") for name in names if is_tracked(name)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root")
    parser.add_argument("--base-ref", help="git ref to compare against for lifecycle checks, e.g. origin/main")
    parser.add_argument(
        "--allow-corrections", action="store_true", help="allow edits to the rationale of accepted records"
    )
    args = parser.parse_args(argv)

    schemas = load_schemas(args.root)
    base = read_git_ref(args.root, args.base_ref) if args.base_ref else None
    errors = validate(read_worktree(args.root), schemas, base, args.allow_corrections)
    for err in errors:
        print(f"ERROR: {err}", file=sys.stderr)
    if errors:
        print(f"{len(errors)} error(s) found", file=sys.stderr)
        return 1
    print("All records valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
