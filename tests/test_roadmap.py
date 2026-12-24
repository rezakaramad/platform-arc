import datetime
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import generate_indexes as gi  # noqa: E402
import roadmap as rm  # noqa: E402
import validate_records as vr  # noqa: E402

URL = "https://github.com/o/r/blob/main"
PROPOSALS = "https://github.com/o/r/discussions/categories/platform-enhancement-proposals"


@pytest.fixture
def repo(tmp_path):
    for name in ["schemas", "templates", "principles", "decisions", "roadmaps"]:
        # Real records must not leak into tests.
        shutil.copytree(ROOT / name, tmp_path / name, ignore=shutil.ignore_patterns("[0-9]*.md"))
    shutil.copy(ROOT / "ROADMAP.md", tmp_path / "ROADMAP.md")
    return tmp_path


def record(repo, directory, number, prefix, status, created="2027-01-10"):
    sections = "\n".join(f"## {s}\n" for s in vr.REQUIRED_SECTIONS[prefix] if s != "Approval")
    (repo / directory / f"{number:04d}-x.md").write_text(
        f"---\nid: {prefix}-{number:04d}\ntitle: Record {number}\nstatus: {status}\ncreated: {created}\n"
        f"owner: devex\nteams: [devex]\ntags: []\nsource_issue: {number}\nrelated: []\n"
        f"supersedes: []\nsuperseded_by: []\n---\n\n{sections}\n## Approval\n\nDone.\n"
    )


def all_files(repo):
    return {p.relative_to(repo).as_posix(): p.read_text() for p in repo.rglob("*.md")}


@pytest.mark.parametrize(
    "day, quarter", [(datetime.date(2027, 1, 1), "2027-Q1"), (datetime.date(2027, 6, 30), "2027-Q2"), (datetime.date(2027, 12, 31), "2027-Q4")]
)
def test_quarter_of(day, quarter):
    assert rm.quarter_of(day) == quarter


def test_previous_quarter_start_wraps_year():
    assert rm.previous_quarter_start("2027-Q1") == datetime.date(2026, 10, 1)


def test_review_links_proposals_and_lists_accepted_records(repo):
    record(repo, "principles", 41, "AP", "accepted")
    record(repo, "decisions", 43, "DR", "accepted")
    record(repo, "decisions", 44, "DR", "rejected")
    record(repo, "decisions", 45, "DR", "proposed", created="2026-01-01")
    body = rm.review(repo, "2027-Q1", URL, PROPOSALS)
    assert f"[Platform Enhancement Proposals]({PROPOSALS})" in body
    accepted = body.split("## Accepted decisions")[1].split("##")[0]
    assert f"[DR-0043]({URL}/decisions/0043-x.md)" in accepted and "AP-0041" in accepted
    assert "DR-0044" not in accepted and "DR-0045" not in accepted
    recent = body.split("## Records created since 2026-10-01")[1].split("##")[0]
    assert "DR-0045" not in recent and "DR-0044" in recent
    assert "Unknown" in body
    assert "- [ ] Observability (SRE)" in body


def test_review_empty_repository(repo):
    body = rm.review(repo, "2027-Q1", URL, PROPOSALS)
    assert body.count("None.") == 2


def test_archive_rolls_over_and_stays_valid(repo):
    base = all_files(repo)
    info = rm.archive(repo)
    assert info == {"archived": "roadmaps/2027.md", "year": 2027, "next_year": 2028}
    assert "status: archived" in (repo / "roadmaps" / "2027.md").read_text()
    assert "year: 2028" in (repo / "ROADMAP.md").read_text()
    for path, content in gi.generate(repo).items():
        path.write_text(content)
    assert vr.validate(all_files(repo), vr.load_schemas(repo), base) == []


def test_archive_refuses_to_overwrite(repo):
    existing = repo / "roadmaps" / "2027.md"
    existing.write_text("keep me")
    with pytest.raises(rm.RoadmapError, match="refusing to overwrite"):
        rm.archive(repo)
    assert existing.read_text() == "keep me"
    assert "year: 2027" in (repo / "ROADMAP.md").read_text()


def test_cli_rejects_invalid_quarter(repo):
    args = ["--root", str(repo), "review", "--quarter", "2027-Q5", "--base-url", URL, "--proposals-url", PROPOSALS]
    assert rm.main(args) == 2
