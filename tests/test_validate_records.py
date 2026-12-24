import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import validate_records as vr  # noqa: E402

SCHEMAS = vr.load_schemas(ROOT)

ROADMAP = """---
year: 2027
status: active
last_reviewed: null
---

# Platform Roadmap 2027

## Container Platform
## DevEx
## Observability (SRE)
## Cross-team initiatives
## Dependencies
## Success measures
## Annual review
"""


def dr(
    number=43,
    status="proposed",
    related="[]",
    supersedes="[]",
    superseded_by="[]",
    approval="_Pending._",
    decision="We use X.",
    extra="",
    **overrides,
):
    meta = {"id": f"DR-{number:04d}", "source_issue": number, "owner": "devex", "teams": "[devex]"}
    meta.update(overrides)
    return f"""---
id: {meta['id']}
title: Secrets integration
status: {status}
created: 2027-01-06
owner: {meta['owner']}
teams: {meta['teams']}
tags: [architecture]
source_issue: {meta['source_issue']}
related: {related}
supersedes: {supersedes}
superseded_by: {superseded_by}
{extra}---

# {meta['id']}: Secrets integration

## Context
## Decision

{decision}

## Alternatives considered
## Consequences
## Approval

{approval}
"""


def ap(number=41, status="proposed", approval="_Pending._"):
    return f"""---
id: AP-{number:04d}
title: Self-service first
status: {status}
created: 2027-01-05
owner: cross-team
teams: [container-platform, devex, site-reliability-engineering-sre]
tags: []
source_issue: {number}
related: []
supersedes: []
superseded_by: []
---

## Statement
## Rationale
## Implications
## Approval

{approval}
"""


def run(files, base=None):
    return vr.validate(files, SCHEMAS, base)


def assert_error(errors, fragment):
    assert any(fragment in e for e in errors), errors


def test_valid_repository():
    files = {
        "ROADMAP.md": ROADMAP,
        "principles/0041-self-service.md": ap(),
        "decisions/0043-secrets.md": dr(related="[AP-0041]"),
    }
    assert run(files) == []


def test_readme_and_templates_are_ignored():
    files = {
        "ROADMAP.md": ROADMAP,
        "decisions/README.md": "# Decision Records",
        "templates/decision-template.md": "id: DR-{{number}}",
    }
    assert run(files) == []


def test_missing_front_matter():
    files = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": "# no front matter"}
    assert_error(run(files), "missing or malformed YAML front matter")


def test_bad_filename():
    files = {"ROADMAP.md": ROADMAP, "decisions/secrets.md": dr()}
    assert_error(run(files), "filename must match")


@pytest.mark.parametrize(
    "overrides, fragment",
    [
        ({"owner": "unknown-team"}, "owner"),
        ({"teams": "[]"}, "teams"),
        ({"teams": "[marketing]"}, "teams.0"),
    ],
)
def test_schema_violations(overrides, fragment):
    files = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(**overrides)}
    assert_error(run(files), fragment)


def test_invalid_status():
    files = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(status="approved")}
    assert_error(run(files), "status")


def test_id_must_match_path():
    files = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(id="DR-0099")}
    assert_error(run(files), "does not match path")


def test_source_issue_must_match_number():
    files = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(source_issue=7)}
    assert_error(run(files), "source_issue 7 must equal record number 43")


def test_missing_section():
    files = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr().replace("## Consequences\n", "")}
    assert_error(run(files), "missing required section '## Consequences'")


def test_duplicate_numbers_across_types():
    files = {"ROADMAP.md": ROADMAP, "principles/0043-x.md": ap(43), "decisions/0043-y.md": dr()}
    assert_error(run(files), "duplicate record number / source issue 43")


def test_unknown_reference():
    files = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(related="[DR-0099]")}
    assert_error(run(files), "references unknown record DR-0099")


def test_self_reference():
    files = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(related="[DR-0043]")}
    assert_error(run(files), "must not reference itself")


def test_rfc_references_are_rejected():
    files = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(related="[RFC-0042]")}
    assert_error(run(files), "related.0")


def test_source_discussion_accepted():
    source = "source_discussion: https://github.com/rezakaramad/platform-arc/discussions/3\n"
    files = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(extra=source)}
    assert run(files) == []


def test_source_discussion_must_be_a_discussion_url():
    source = "source_discussion: https://github.com/rezakaramad/platform-arc/issues/3\n"
    files = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(extra=source)}
    assert_error(run(files), "source_discussion")


def test_resolved_status_requires_approval():
    files = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(status="accepted")}
    assert_error(run(files), "requires a completed '## Approval'")


def test_resolved_status_with_approval_passes():
    files = {
        "ROADMAP.md": ROADMAP,
        "decisions/0043-x.md": dr(status="accepted", approval="Accepted by @a (devex) on 2027-02-01, see #43."),
    }
    assert run(files) == []


def test_supersession_must_be_reciprocal():
    files = {
        "ROADMAP.md": ROADMAP,
        "decisions/0043-old.md": dr(43, status="accepted", approval="Approved."),
        "decisions/0050-new.md": dr(50, supersedes="[DR-0043]"),
    }
    assert_error(run(files), "does not list DR-0050 in superseded_by")


def test_superseded_requires_superseded_by():
    files = {"ROADMAP.md": ROADMAP, "decisions/0043-old.md": dr(status="superseded", approval="Approved.")}
    assert_error(run(files), "must list superseded_by")


def test_valid_supersession():
    files = {
        "ROADMAP.md": ROADMAP,
        "decisions/0043-old.md": dr(43, status="superseded", superseded_by="[DR-0050]", approval="Approved."),
        "decisions/0050-new.md": dr(50, supersedes="[DR-0043]"),
    }
    assert run(files) == []


def test_roadmap_required():
    assert_error(run({}), "missing current annual roadmap")


def test_roadmap_missing_section():
    files = {"ROADMAP.md": ROADMAP.replace("## DevEx\n", "")}
    assert_error(run(files), "missing required section '## DevEx'")


def test_archived_roadmap_must_match_year():
    archived = ROADMAP.replace("status: active", "status: archived").replace("2027", "2025")
    files = {"ROADMAP.md": ROADMAP, "roadmaps/2026.md": archived}
    assert_error(run(files), "does not match filename")


def test_current_roadmap_year_already_archived():
    archived = ROADMAP.replace("status: active", "status: archived")
    files = {"ROADMAP.md": ROADMAP, "roadmaps/2027.md": archived}
    assert_error(run(files), "already archived")


# Lifecycle checks against the base branch


@pytest.mark.parametrize("status", ["proposed", "accepted", "rejected"])
def test_new_record_can_be_merged_decided(status):
    base = {"ROADMAP.md": ROADMAP}
    head = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(status=status, approval="Approved by @a, 2027-02-01.")}
    assert run(head, base) == []


def test_new_record_accepted_without_approval_fails():
    base = {"ROADMAP.md": ROADMAP}
    head = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(status="accepted")}
    assert_error(run(head, base), "requires a completed '## Approval'")


@pytest.mark.parametrize("status", ["superseded", "deprecated"])
def test_new_record_cannot_start_superseded_or_deprecated(status):
    base = {"ROADMAP.md": ROADMAP}
    head = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(status=status, superseded_by="[DR-0043]", approval="x")}
    assert_error(run(head, base), "new records must be one of: accepted, proposed, rejected")


@pytest.mark.parametrize("old, new", [("proposed", "accepted"), ("proposed", "rejected"), ("accepted", "deprecated")])
def test_allowed_transitions(old, new):
    base = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(status=old, approval="Done.")}
    head = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(status=new, approval="Done.")}
    assert run(head, base) == []


@pytest.mark.parametrize("old, new", [("rejected", "accepted"), ("deprecated", "accepted"), ("rejected", "proposed")])
def test_disallowed_transitions(old, new):
    base = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(status=old, approval="Done.")}
    head = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(status=new, approval="Done.")}
    assert_error(run(head, base), f"'{old}' -> '{new}' is not allowed")


def test_decision_cannot_be_reopened():
    base = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(status="accepted", approval="Approved.")}
    head = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(status="proposed")}
    assert_error(run(head, base), "'accepted' -> 'proposed' is not allowed")


def test_record_deletion_rejected():
    base = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr()}
    assert_error(run({"ROADMAP.md": ROADMAP}, base), "was removed or renamed")


def test_record_move_rejected():
    base = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr()}
    head = {"ROADMAP.md": ROADMAP, "decisions/0043-renamed.md": dr()}
    assert_error(run(head, base), "moved from decisions/0043-x.md")


def test_archived_roadmap_immutable():
    archived = ROADMAP.replace("status: active", "status: archived").replace("2027", "2026")
    base = {"ROADMAP.md": ROADMAP, "roadmaps/2026.md": archived}
    head = {"ROADMAP.md": ROADMAP, "roadmaps/2026.md": archived + "\nedited\n"}
    assert_error(run(head, base), "archived roadmaps are immutable")


ACCEPTED = {"status": "accepted", "approval": "Approved by @a (devex), 2027-02-01."}


def test_accepted_decision_rationale_is_protected():
    base = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(**ACCEPTED)}
    head = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(**ACCEPTED, decision="We use Y.")}
    assert_error(run(head, base), "'## Decision' of accepted DR-0043 must not change")


def test_rationale_correction_allowed_with_override():
    base = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(**ACCEPTED)}
    head = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(**ACCEPTED, decision="We use X (typo fixed).")}
    assert vr.validate(head, SCHEMAS, base, allow_corrections=True) == []


def test_whitespace_and_comment_changes_are_not_rationale_changes():
    base = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(**ACCEPTED, decision="We use\nX.")}
    head = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(**ACCEPTED, decision="We use X. <!-- note -->")}
    assert run(head, base) == []


def test_proposed_decision_can_be_edited():
    base = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr()}
    head = {"ROADMAP.md": ROADMAP, "decisions/0043-x.md": dr(decision="We use Y.")}
    assert run(head, base) == []


def test_superseding_keeps_old_rationale():
    base = {"ROADMAP.md": ROADMAP, "decisions/0043-old.md": dr(43, **ACCEPTED)}
    head = {
        "ROADMAP.md": ROADMAP,
        "decisions/0043-old.md": dr(43, status="superseded", superseded_by="[DR-0050]", approval=ACCEPTED["approval"]),
        "decisions/0050-new.md": dr(50, supersedes="[DR-0043]", decision="We use Y."),
    }
    assert run(head, base) == []
