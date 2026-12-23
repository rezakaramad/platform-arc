# Contributing to Platform ARC

Platform ARC holds the principles, RFCs, decisions and annual roadmap of the platform domain: Container Platform, DevEx and Observability (SRE). Git is the source of truth; GitHub Issues carry discussion; Projects track delivery.

**AI drafts and reviews; scripts validate; humans decide.**

## Record types

| Artifact | ID | Path | Initial status | Template |
| --- | --- | --- | --- | --- |
| Principle | AP-0041 | `principles/0041-self-service.md` | proposed | [principle](templates/principle-template.md) |
| RFC | RFC-0042 | `rfcs/0042-unified-secrets.md` | idea | [rfc](templates/rfc-template.md) |
| Decision | DR-0043 | `decisions/0043-secrets-integration.md` | proposed | [decision](templates/decision-template.md) |
| Roadmap | year | `ROADMAP.md` | active | [roadmap](templates/roadmap-template.md) |

- The record number is the **intake issue number**, padded to four digits. One issue = one record. Gaps are intentional.
- Filenames are `NNNN-kebab-case-slug.md`. IDs and paths never change after merge; records are never deleted.
- Decisions of every category (architecture, operations, security, ...) are DRs, distinguished by `tags`.
- Teams: `container-platform`, `devex`, `site-reliability-engineering-sre`. `owner` may also be `cross-team`.

## Lifecycle

| Artifact | Allowed transitions |
| --- | --- |
| RFC | idea → draft → in-review → accepted / rejected / deferred; deferred → draft |
| Decision, Principle | proposed → accepted / rejected; accepted → superseded / deprecated |
| Roadmap | active annual document → archived snapshot in `roadmaps/YYYY.md` |

- **Merging a record does not accept it.** Only the `status` field counts.
- Moving to a resolved status requires a status-change PR that fills the `## Resolution` (RFC) or `## Approval` (DR/AP) section with who decided, when and a link to the discussion.
- Accepted decision rationale is preserved. Material changes need a new DR with `supersedes`, and the old DR gets `superseded_by` plus status `superseded`, in the same PR.
- An accepted RFC may lead to zero or more DRs, each with its own intake issue.

## How to contribute

1. Open an issue with the matching form (New RFC, New Decision Record, New Principle, Roadmap initiative).
2. Create a branch from `main`, e.g. `rfc/0042-unified-secrets-management`.
3. Copy the template, replace the `{{...}}` placeholders and leave unknowns explicit.
4. Validate locally:

   ```sh
   pip install -r requirements.txt
   python -m pytest -q tests
   python scripts/validate_records.py --base-ref origin/main
   ```

5. Open a PR using `Refs #<issue>` (not `Closes`). Keep the issue open while the proposal is active; close it when the record reaches its terminal state.
6. Roadmap proposals edit `ROADMAP.md` directly; they do not create a numbered record.

## Approval rules

| Change | Required approval |
| --- | --- |
| Team-specific RFC/DR resolution | Owning team, plus each team listed in `teams` |
| Cross-team RFC/DR and all principles | One representative from each of the three teams |
| Roadmap changes | One representative from each team whose section changes |
| Scripts, schemas, workflows | Repository maintainers |

CODEOWNERS requests reviews from all three teams but does not by itself enforce approval from every affected team. Reviewers check the table above before approving status changes.

## Labels

| Group | Labels |
| --- | --- |
| Type | `type:rfc`, `type:decision`, `type:principle`, `type:roadmap` |
| Team | `team:container-platform`, `team:devex`, `team:site-reliability-engineering-sre`, `team:cross-team` |
| Status | `status:intake`, `status:draft`, `status:in-review`, `status:resolved` |
