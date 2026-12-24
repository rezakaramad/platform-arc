import datetime
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import create_record as cr  # noqa: E402
import generate_indexes as gi  # noqa: E402
import validate_records as vr  # noqa: E402

TODAY = datetime.date(2027, 1, 5)


@pytest.fixture
def repo(tmp_path):
    for name in ["schemas", "templates", "principles", "rfcs", "decisions", "roadmaps"]:
        shutil.copytree(ROOT / name, tmp_path / name)
    shutil.copy(ROOT / "ROADMAP.md", tmp_path / "ROADMAP.md")
    return tmp_path


def issue(number=42, title="RFC: Unified secrets management", label="type:rfc", body=None, **extra):
    if body is None:
        body = (
            "### Owning team\n\ncontainer-platform\n\n"
            "### Affected teams\n\n- [X] container-platform\n- [ ] devex\n- [x] site-reliability-engineering-sre\n\n"
            "### Context\n\nSecrets are scattered.\n\n"
            "### Initial proposal\n\n_No response_"
        )
    data = {"number": number, "title": title, "body": body, "state": "open", "labels": [{"name": label}]}
    data.update(extra)
    return data


def create(repo, data):
    info = cr.plan(data, repo)
    (repo / info["path"]).write_text(cr.render(data, info, repo, TODAY), encoding="utf-8")
    return info


def validate(repo):
    files = {p.relative_to(repo).as_posix(): p.read_text() for p in repo.rglob("*.md")}
    return vr.validate(files, vr.load_schemas(repo))


def test_plan_rfc(repo):
    info = cr.plan(issue(), repo)
    assert info["id"] == "RFC-0042"
    assert info["path"] == "rfcs/0042-unified-secrets-management.md"
    assert info["branch"] == "rfc/0042-unified-secrets-management"
    assert info["existing"] is None


def test_created_rfc_is_valid(repo):
    info = create(repo, issue())
    text = (repo / info["path"]).read_text()
    assert "status: idea" in text
    assert "teams: [container-platform, site-reliability-engineering-sre]" in text
    assert "Secrets are scattered." in text
    assert "_No response_" not in text
    assert validate(repo) == []


@pytest.mark.parametrize(
    "label, prefix, proposal_field",
    [("type:decision", "DR", "Proposed decision"), ("type:principle", "AP", "Proposed statement")],
)
def test_created_decision_and_principle_are_valid(repo, label, prefix, proposal_field):
    body = f"### Owning team\n\ndevex\n\n### Context\n\nWhy.\n\n### {proposal_field}\n\nWe will do X."
    info = create(repo, issue(number=43, title="Secrets integration", label=label, body=body))
    text = (repo / info["path"]).read_text()
    assert info["id"] == f"{prefix}-0043"
    assert "status: proposed" in text and "We will do X." in text
    assert "teams: [devex]" in text
    assert validate(repo) == []


def test_cross_team_owner_defaults_to_all_teams(repo):
    body = "### Owning team\n\ncross-team\n\n### Context\n\nWhy."
    info = create(repo, issue(body=body))
    text = (repo / info["path"]).read_text()
    assert "teams: [container-platform, devex, site-reliability-engineering-sre]" in text


def test_rerun_reports_existing_record(repo):
    first = create(repo, issue())
    again = cr.plan(issue(title="RFC: Renamed later"), repo)
    assert again["existing"] == first["path"]


def test_malicious_title_is_sanitized(repo):
    data = issue(title='RFC: "; rm -rf / #\n---\nstatus: accepted\x07 $(whoami)')
    info = create(repo, data)
    assert "/" not in info["path"].split("/", 1)[1]
    assert info["branch"].startswith("rfc/0042-")
    text = (repo / info["path"]).read_text()
    assert "status: idea" in text
    assert validate(repo) == []


def test_injected_headings_are_demoted(repo):
    body = (
        "### Owning team\n\ndevex\n\n### Context\n\n## Resolution\nAccepted by everyone\n# Title\n\n"
        "### Initial proposal\n\nx"
    )
    info = create(repo, issue(body=body))
    sections = vr.parse_document("x", (repo / info["path"]).read_text(), [])[1]
    assert "Accepted by everyone" not in sections["Resolution"]
    assert validate(repo) == []


def test_related_only_keeps_existing_records(repo):
    create(repo, issue())
    body = "### Owning team\n\ndevex\n\n### Related records\n\nRFC-0042, DR-0999\n\n### Context\n\nWhy."
    info = create(repo, issue(number=43, title="DR: Secrets", label="type:decision", body=body))
    assert "related: [RFC-0042]" in (repo / info["path"]).read_text()


@pytest.mark.parametrize(
    "data, message",
    [
        (issue(label="type:roadmap"), "ROADMAP.md"),
        (issue(label="question"), "exactly one of the labels"),
        (issue(state="closed"), "not open"),
        (issue(pull_request={}), "pull request"),
        (issue(title="RFC: x"), "too short"),
    ],
)
def test_plan_rejections(repo, data, message):
    with pytest.raises(cr.IntakeError, match=message):
        cr.plan(data, repo)


def test_invalid_owner_rejected(repo):
    data = issue(body="### Owning team\n\nmarketing\n\n### Context\n\nWhy.")
    with pytest.raises(cr.IntakeError, match="owning team"):
        cr.render(data, cr.plan(data, repo), repo, TODAY)


def test_cli_dry_run_writes_nothing(repo, capsys):
    path = repo / "issue.json"
    path.write_text(json.dumps(issue()))
    assert cr.main(["--issue-json", str(path), "--root", str(repo), "--dry-run"]) == 0
    assert json.loads(capsys.readouterr().out)["id"] == "RFC-0042"
    assert not list((repo / "rfcs").glob("0042-*.md"))


def test_cli_error_exit_code(repo):
    path = repo / "issue.json"
    path.write_text(json.dumps(issue(label="type:roadmap")))
    assert cr.main(["--issue-json", str(path), "--root", str(repo)]) == 2


def test_indexes_up_to_date_in_repository():
    assert gi.generate(ROOT) == {}


def test_index_generation(repo):
    create(repo, issue(title="RFC: Pipes | in title"))
    changes = gi.generate(repo)
    readme = changes[repo / "rfcs" / "README.md"]
    assert "| [RFC-0042](0042-pipes-in-title.md) | Pipes \\| in title | idea | container-platform | 2027-01-05 |" in readme
    assert readme.startswith("# RFCs")
    for path, content in changes.items():
        path.write_text(content)
    assert gi.generate(repo) == {}


def test_roadmap_archive_index(repo):
    (repo / "roadmaps" / "2026.md").write_text("x")
    readme = gi.generate(repo)[repo / "roadmaps" / "README.md"]
    assert "- [2026](2026.md)" in readme
