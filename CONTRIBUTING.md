# Contributing to Platform ARC

Platform ARC holds the principles, decisions and annual roadmap of the platform domain: Container Platform, DevEx and Observability (SRE). Ideas are proposed and discussed as **Platform Enhancement Proposals** (PEPs) in GitHub Discussions; accepted outcomes are recorded here in Git, which is the source of truth.

**AI drafts and reviews; scripts validate; humans decide.**

## Proposals

1. Start a discussion in the [Platform Enhancement Proposals](https://github.com/rezakaramad/platform-arc/discussions/categories/platform-enhancement-proposals) category. The form gives it structure and the `pep:draft` label.
2. Discuss and refine it in the thread; edit the original post as the proposal evolves. Move it to `pep:in-review` when the author asks for a decision.
3. The approvers below decide in the thread and set `pep:accepted`, `pep:rejected` or `pep:withdrawn`, then close the discussion.
4. Each decision or principle that follows from an accepted proposal gets its own intake issue (with the discussion as **Source proposal**) and becomes a record below.

## Record types

| Artifact | ID | Path | Initial status | Template |
| --- | --- | --- | --- | --- |
| Principle | AP-0041 | `principles/0041-self-service.md` | proposed | [principle](templates/principle-template.md) |
| Decision | DR-0043 | `decisions/0043-secrets-integration.md` | proposed | [decision](templates/decision-template.md) |
| Roadmap | year | `ROADMAP.md` | active | [roadmap](templates/roadmap-template.md) |

- The record number is the **intake issue number**, padded to four digits. One issue = one record. Gaps are intentional.
- Filenames are `NNNN-kebab-case-slug.md`. IDs and paths never change after merge; records are never deleted.
- Decisions of every category (architecture, operations, security, ...) are DRs, distinguished by `tags`.
- Optional `source_discussion` links the proposal discussion a record came from.
- Teams: `container-platform`, `devex`, `site-reliability-engineering-sre`. `owner` may also be `cross-team`.

## Lifecycle

| Artifact | Allowed transitions |
| --- | --- |
| Proposal (discussion) | `pep:draft` → `pep:in-review` → `pep:accepted` / `pep:rejected` / `pep:withdrawn` |
| Decision, Principle | proposed → accepted / rejected; accepted → superseded / deprecated |
| Roadmap | active annual document → archived snapshot in `roadmaps/YYYY.md` |

- **Merging the PR is the decision.** Before merging, set `status` to `accepted` or `rejected` and fill in `## Approval` with who decided, when and a link to the discussion (write links as `[#11](url)`, not bare URLs). Run `python scripts/generate_indexes.py` and commit the updated README in the same PR. CI rejects `accepted`/`rejected` without a filled Approval section.
- A record may be merged as `proposed` only if the decision is deliberately left open; a later PR then sets the final status.
- Accepted decision rationale is preserved: CI rejects edits to the rationale sections of accepted, superseded or deprecated DRs and principles. Material changes need a new DR with `supersedes`, and the old DR gets `superseded_by` plus status `superseded`, in the same PR. Typo-level fixes can be made in a PR labelled `correction`, which reviewers must approve.

## How to contribute a record

1. Open an issue with the matching form (New Decision Record, New Principle, Roadmap initiative).
2. A maintainer applies the `create-record` label (or runs the **Create record** workflow with the issue number). Automation creates a branch such as `decision/0043-secrets-integration`, fills the template from the issue, updates the indexes and opens a **draft** PR. Reruns return the existing PR instead of creating a duplicate.
3. Complete the record on that branch, then click **Ready for review**. This runs the required checks and requests reviewers; draft PRs opened by automation do not run checks until then.
4. When reviewers agree, set the final status and `## Approval` in the same PR (see Lifecycle), then reviewers approve the final version and the PR is merged.

To create a record manually instead, branch from `main`, copy the template, replace the `{{...}}` placeholders, run `python scripts/generate_indexes.py`, and validate locally:

```sh
pip install -r requirements.txt
python -m pytest -q tests
python scripts/validate_records.py --base-ref origin/main
```

In both cases:

- PRs use `Closes #<issue>`, so merging the decided record closes the intake issue. If you merge a record as `proposed`, use `Refs #<issue>` instead.
- Roadmap proposals edit `ROADMAP.md` directly; they do not create a numbered record.

## Roadmap lifecycle

- On the first day of each quarter, the **Quarterly roadmap review** workflow opens one review issue linking open proposals and listing accepted decisions and recent records. Each team reviews its section and opens a roadmap update PR that sets `last_reviewed`. The [review-roadmap prompt](.github/prompts/review-roadmap.prompt.md) can help prepare it.
- At year end, a maintainer runs **Archive roadmap** with the year. It opens a draft PR that moves `ROADMAP.md` to `roadmaps/YYYY.md` and starts the next year from the template; carry unfinished initiatives over on that branch. Archives are never overwritten or edited.

## Approval rules

| Change | Required approval |
| --- | --- |
| Accepting a team-specific proposal or DR | Owning team, plus each team listed in `teams` |
| Accepting a cross-team proposal or DR, and all principles | One representative from each of the three teams |
| Roadmap changes | One representative from each team whose section changes |
| Scripts, schemas, workflows | Repository maintainers |

CODEOWNERS requests reviews from all three teams but does not by itself enforce approval from every affected team. Reviewers check the table above before approving status changes.

## Labels

| Group | Labels |
| --- | --- |
| Type | `type:decision`, `type:principle`, `type:roadmap` |
| Proposal | `pep:draft`, `pep:in-review`, `pep:accepted`, `pep:rejected`, `pep:withdrawn` (discussions) |
| Team | `team:container-platform`, `team:devex`, `team:site-reliability-engineering-sre`, `team:cross-team` |
| Status | `status:intake`, `status:draft`, `status:in-review`, `status:resolved` |
| Automation | `create-record` (maintainers only; removed automatically after the run) |
| Review | `correction` (allows reviewed fixes to accepted rationale) |
