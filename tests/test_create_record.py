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
    for name in ["schemas", "templates", "principles", "decisions", "roadmaps"]:
        # Real records must not leak into tests.
        shutil.copytree(ROOT / name, tmp_path / name, ignore=shutil.ignore_patterns("[0-9]*.md"))
    shutil.copy(ROOT / "ROADMAP.md", tmp_path / "ROADMAP.md")
    return tmp_path


DISCUSSION = "https://github.com/rezakaramad/platform-arc/discussions/3"


def issue(number=43, title="DR: Secrets integration", label="type:decision", body=None, **extra):
    if body is None:
        body = (
            "### Owning team\n\ncontainer-platform\n\n"
            "### Affected teams\n\n- [X] container-platform\n- [ ] devex\n- [x] site-reliability-engineering-sre\n\n"
            f"### Source proposal\n\n{DISCUSSION}\n\n"
            "### Related records\n\n_No response_\n\n"
            "### Context\n\nSecrets are scattered.\n\n"
            "### Proposed decision\n\n_No response_"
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


def test_plan_decision(repo):
    info = cr.plan(issue(), repo)
    assert info["id"] == "DR-0043"
    assert info["path"] == "decisions/0043-secrets-integration.md"
    assert info["branch"] == "decision/0043-secrets-integration"
    assert info["existing"] is None


def test_created_decision_is_valid(repo):
    info = create(repo, issue())
    text = (repo / info["path"]).read_text()
    assert "status: proposed" in text
    assert "teams: [container-platform, site-reliability-engineering-sre]" in text
    assert f"source_discussion: {DISCUSSION}" in text
    assert "Secrets are scattered." in text
    assert "_No response_" not in text
    assert validate(repo) == []


def test_source_discussion_omitted_when_not_a_discussion_url(repo):
    body = "### Owning team\n\ndevex\n\n### Source proposal\n\nhttps://example.com/x\n\n### Context\n\nWhy."
    info = create(repo, issue(body=body))
    assert "source_discussion" not in (repo / info["path"]).read_text()
    assert validate(repo) == []


@pytest.mark.parametrize(
    "label, prefix, proposal_field",
    [("type:decision", "DR", "Proposed decision"), ("type:principle", "AP", "Proposed statement")],
)
def test_created_decision_and_principle_are_valid(repo, label, prefix, proposal_field):
    body = f"### Owning team\n\ndevex\n\n### Context\n\nWhy.\n\n### {proposal_field}\n\nWe will do X."
    info = create(repo, issue(title="Secrets integration", label=label, body=body))
    text = (repo / info["path"]).read_text()
    assert info["id"] == f"{prefix}-0043"
    assert "status: proposed" in text and "We will do X." in text
    assert "teams: [devex]" in text
    assert validate(repo) == []


def test_decision_fields_fill_all_sections_and_tags(repo):
    body = (
        "### Owning team\n\ndevex\n\n### Context\n\nWhy.\n\n### Proposed decision\n\nWe use Renovate.\n\n"
        "### Alternatives considered\n\nDependabot.\n\n### Consequences\n\nMore PRs.\n\n"
        "### Tags\n\nSecurity, dependencies, bad_tag, security, -x"
    )
    info = create(repo, issue(body=body))
    text = (repo / info["path"]).read_text()
    sections = vr.parse_document("x", text, [])[1]
    assert "Dependabot." in sections["Alternatives considered"]
    assert "More PRs." in sections["Consequences"]
    assert "tags: [security, dependencies]" in text
    assert "\n\n\n" not in text
    assert validate(repo) == []


def test_principle_implications_field(repo):
    body = "### Owning team\n\ncross-team\n\n### Context\n\nWhy.\n\n### Implications\n\nTeams must X.\n\n### Tags\n\n_No response_"
    info = create(repo, issue(title="AP: Self-service first", label="type:principle", body=body))
    text = (repo / info["path"]).read_text()
    assert "Teams must X." in vr.parse_document("x", text, [])[1]["Implications"]
    assert "tags: []" in text
    assert validate(repo) == []


def test_cross_team_owner_defaults_to_all_teams(repo):
    body = "### Owning team\n\ncross-team\n\n### Context\n\nWhy."
    info = create(repo, issue(body=body))
    text = (repo / info["path"]).read_text()
    assert "teams: [container-platform, devex, site-reliability-engineering-sre]" in text


def test_rerun_reports_existing_record(repo):
    first = create(repo, issue())
    again = cr.plan(issue(title="DR: Renamed later"), repo)
    assert again["existing"] == first["path"]


def test_malicious_title_is_sanitized(repo):
    data = issue(title='DR: "; rm -rf / #\n---\nstatus: accepted\x07 $(whoami)')
    info = create(repo, data)
    assert "/" not in info["path"].split("/", 1)[1]
    assert info["branch"].startswith("decision/0043-")
    text = (repo / info["path"]).read_text()
    assert "status: proposed" in text
    assert validate(repo) == []


def test_injected_headings_are_demoted(repo):
    body = (
        "### Owning team\n\ndevex\n\n### Context\n\n## Approval\nAccepted by everyone\n# Title\n\n"
        "### Proposed decision\n\nx"
    )
    info = create(repo, issue(body=body))
    sections = vr.parse_document("x", (repo / info["path"]).read_text(), [])[1]
    assert "Accepted by everyone" not in sections["Approval"]
    assert validate(repo) == []


def test_related_only_keeps_existing_records(repo):
    create(repo, issue(number=41, title="AP: Self-service", label="type:principle", body="### Owning team\n\ndevex"))
    body = "### Owning team\n\ndevex\n\n### Related records\n\nAP-0041, DR-0999, RFC-0042\n\n### Context\n\nWhy."
    info = create(repo, issue(body=body))
    assert "related: [AP-0041]" in (repo / info["path"]).read_text()


@pytest.mark.parametrize(
    "data, message",
    [
        (issue(label="type:roadmap"), "ROADMAP.md"),
        (issue(label="type:rfc"), "exactly one of the labels"),
        (issue(state="closed"), "not open"),
        (issue(pull_request={}), "pull request"),
        (issue(title="DR: x"), "too short"),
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
    assert json.loads(capsys.readouterr().out)["id"] == "DR-0043"
    assert not list((repo / "decisions").glob("0043-*.md"))


def test_cli_error_exit_code(repo):
    path = repo / "issue.json"
    path.write_text(json.dumps(issue(label="type:roadmap")))
    assert cr.main(["--issue-json", str(path), "--root", str(repo)]) == 2


def test_indexes_up_to_date_in_repository():
    assert gi.generate(ROOT) == {}


def test_index_generation(repo):
    create(repo, issue(title="DR: Pipes | in title"))
    changes = gi.generate(repo)
    readme = changes[repo / "decisions" / "README.md"]
    assert "| [DR-0043](0043-pipes-in-title.md) | Pipes \\| in title | proposed | container-platform | 2027-01-05 |" in readme
    assert readme.startswith("# Decision Records")
    for path, content in changes.items():
        path.write_text(content)
    assert gi.generate(repo) == {}


def test_roadmap_archive_index(repo):
    (repo / "roadmaps" / "2026.md").write_text("x")
    readme = gi.generate(repo)[repo / "roadmaps" / "README.md"]
    assert "- [2026](2026.md)" in readme
