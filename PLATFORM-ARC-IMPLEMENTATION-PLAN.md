# Platform ARC — Implementation Plan

**Status:** Proposed  
**Scope:** Container Platform, DevEx, Observability (SRE)  
**Objective:** Make architecture contributions self-service, traceable and AI-assisted without adding unnecessary governance overhead.

## 1. Design decisions

- Git and Markdown are the authoritative source for principles, decisions and annual roadmaps.
- Proposals and brainstorming happen as Platform Enhancement Proposals (PEPs) in GitHub Discussions, with a category form and `pep:*` status labels. RFC files are not used; accepted PEPs become DRs or principles that link back via `source_discussion`.
- Use generic Decision Records (DRs), with tags for architecture, operations, security and other categories. Do not introduce a separate ADR directory.
- Keep one current annual `ROADMAP.md`, reviewed quarterly; archive previous years under `roadmaps/`.
- Use GitHub Issues for intake and ongoing discussion, and pull requests for document changes. Labels and generated directory indexes provide tracking; GitHub Projects is not used.
- Protect `main`; automation creates short-lived branches and draft PRs, never commits directly to `main`.
- Use originating issue numbers as record identifiers, padded to at least four digits. Each new record gets its own intake issue; gaps are intentional.
- Merging the record PR is the decision: before merging, a human sets `status` to `accepted` or `rejected` and documents the approval in the record. No separate status-change PR.
- AI drafts and reviews; deterministic scripts validate; humans decide.

## 2. Target repository structure

```text
platform-arc/
├── .github/
│   ├── CODEOWNERS
│   ├── copilot-instructions.md
│   ├── pull_request_template.md
│   ├── DISCUSSION_TEMPLATE/
│   │   └── platform-enhancement-proposals.yml
│   ├── ISSUE_TEMPLATE/
│   │   ├── new-decision.yml
│   │   ├── new-principle.yml
│   │   └── roadmap-initiative.yml
│   ├── workflows/
│   │   ├── create-record.yml
│   │   ├── validate-records.yml
│   │   ├── quarterly-review.yml
│   │   └── archive-roadmap.yml
│   ├── prompts/
│   │   ├── new-decision.prompt.md
│   │   ├── new-principle.prompt.md
│   │   └── review-roadmap.prompt.md
│   └── agents/
│       ├── architect.agent.md
│       └── architecture-reviewer.agent.md
├── scripts/
│   ├── create_record.py
│   ├── validate_records.py
│   ├── generate_indexes.py
│   └── roadmap.py
├── schemas/
│   ├── principle.schema.json
│   ├── decision.schema.json
│   └── roadmap.schema.json
├── tests/
├── principles/README.md
├── decisions/README.md
├── roadmaps/README.md
├── templates/
│   ├── principle-template.md
│   ├── decision-template.md
│   └── roadmap-template.md
├── AGENTS.md
├── ROADMAP.md
├── CONTRIBUTING.md
└── README.md
```

This is the target state, not a requirement to build every component immediately. If CODEOWNERS already exists at the root, move it rather than maintaining two copies.

## 3. Record conventions

| Artifact | ID | Path | Initial status |
| --- | --- | --- | --- |
| Proposal | discussion number | GitHub Discussions (not in Git) | `pep:draft` |
| Principle | AP-0041 | principles/0041-self-service.md | proposed |
| Decision | DR-0043 | decisions/0043-secrets-integration.md | proposed |
| Roadmap | Year | ROADMAP.md | active |

Example decision front matter:

```yaml
---
id: DR-0043
title: Secrets integration
status: proposed
created: 2027-01-05
owner: container-platform
teams: [container-platform, devex]
tags: [security, architecture]
source_issue: 43
related: []
supersedes: []
superseded_by: []
source_discussion: https://github.com/rezakaramad/platform-arc/discussions/3
---
```

Dates, IDs and initiatives in this plan are examples. Use actual repository values when implementing.

### Lifecycle

| Artifact | Allowed progression |
| --- | --- |
| Proposal | `pep:draft` → `pep:in-review` → `pep:accepted` / `pep:rejected` / `pep:withdrawn` (labels) |
| Decision | proposed → accepted / rejected; accepted → superseded / deprecated |
| Principle | proposed → accepted / rejected; accepted → superseded / deprecated |
| Roadmap | annual living document → archived snapshot |

An accepted proposal indicates agreement on the direction, not necessarily every resulting decision. One proposal may yield zero or multiple DRs. Preserve accepted decision rationale; material changes require a new DR with explicit supersession links. Corrections can use reviewed PRs.

## 4. Contribution workflow

```mermaid
flowchart TD
    P[Start PEP discussion] --> Q[Discuss and refine]
    Q --> R{Accepted?}
    R -- no --> S[Close as rejected / withdrawn]
    R -- yes --> A[Submit decision/principle issue form]
    A --> B[Authorized create-record trigger]
    B --> C[Generate template and record ID]
    C --> D[Create branch from main]
    D --> E[Open draft PR]
    E --> F[Validate and optionally request AI review]
    F --> G[Human review]
    G --> H[Set status accepted/rejected and fill Approval in the same PR]
    H --> J[Merge: record decided, issue closed]
```

The initial PR uses `Closes #<issue>`, so merging the decided record closes the intake issue. A record merged as `proposed` (decision deliberately left open) uses `Refs` instead and gets its final status in a later PR. Roadmap proposals update the existing ROADMAP.md rather than creating a numbered record.

## 5. Phase 1 — Foundation (MVP)

- [x] Confirm record templates, metadata schema, naming and status transitions.
- [x] Create the repository structure and document contribution rules.
- [x] Add GitHub Issue Forms with title, owning team, affected teams, context and optional initial proposal.
- [ ] Add labels for artifact type, team and lifecycle status.
- [x] Configure CODEOWNERS with real organization team slugs.
- [ ] Protect main with required PR reviews and validation checks; dismiss stale approvals where appropriate.
- [x] Define who may accept each artifact and when cross-team approval is required.
- [x] Implement `validate_records.py` and tests.
- [ ] Pilot one PEP, one DR and one roadmap change with the three teams.

**Exit criteria:** Contributors can submit and merge valid records manually; invalid records fail CI; acceptance requires explicit human review.

## 6. Phase 2 — Record creation automation

### `create-record.yml`

Trigger on an authorized maintainer applying a `create-record` label to an intake issue, or on `workflow_dispatch` with an issue number. Do not execute arbitrary issue text as shell commands.

Implementation steps:

- [x] Fetch the issue and validate the requester/trigger authorization and artifact type.
- [x] Check out the latest `main` and load the matching trusted template.
- [x] Derive the ID from the issue number; sanitize the title into a bounded filename slug.
- [x] Check whether a record or open PR already exists for this issue; return its link on reruns.
- [x] Create a dedicated branch, e.g. `decision/0043-secrets-integration`.
- [x] Generate Markdown and metadata using `create_record.py`; leave missing information explicit.
- [x] Generate updated directory indexes in the same branch.
- [x] Validate the result, commit, push and open a draft PR targeting `main`.
- [x] Link the issue and PR, apply labels and notify relevant reviewers when ready for review.
- [x] Remove the trigger label after success; report failures without closing the issue.

Use a concurrency group keyed by issue number and avoid cancelling active write operations. Recheck uniqueness in PR CI against the latest base. Use merge queue or require up-to-date branches to prevent conflicting index changes.

### Branch strategy

| Type | Example |
| --- | --- |
| Decision | decision/0043-secrets-integration |
| Principle | principle/0041-self-service |
| Roadmap | roadmap/0044-onboarding |

Delete branches after merge. Later updates use fresh branches. No develop branch is needed.

### Authentication and permissions

Prefer a narrowly scoped GitHub App installation token for automated branch/PR creation, subject to organization policy. Grant only required repository permissions (typically contents and pull requests write, issues write for comments/labels). The default GITHUB_TOKEN can suppress downstream workflow events or encounter approval restrictions; verify that generated PRs actually run required checks. Do not bypass branch protection. Keep secrets out of untrusted PR execution. Pin third-party actions to reviewed commit SHAs.

**Exit criteria:** One authorized issue produces one draft PR; retries do not duplicate records; parallel submissions remain unique; required PR checks run; main is unchanged until human-approved merge.

## 7. Phase 3 — Validation and indexes

### `validate-records.yml`

Run on PRs and relevant merge-queue events if enabled. Use read-only permissions. Validate:

- [x] Markdown syntax and YAML front matter against schemas.
- [x] Required sections, allowed statuses, team names and ID/path consistency.
- [x] Unique IDs and source issues; valid local references and supersession links.
- [x] Allowed status transitions and preservation of accepted decision rationale.
- [x] Generated indexes are up to date.
- [x] Unit tests for invalid input, duplicate IDs, missing links and lifecycle changes.

Keep required checks deterministic. AI review must not be a required correctness gate.

### Generated indexes

Use `generate_indexes.py` to render stable, sorted tables of ID, title, status, owner and links. Preserve introductory text using explicit generated-section markers. Generate indexes in the same PR as record changes; CI checks for drift. This avoids a post-merge bot commit or recursive PR loop.

**Exit criteria:** Indexes are consistent and invalid references are rejected.

## 8. Phase 4 — AI-assisted workflows

### Repository context

- [x] Add `.github/copilot-instructions.md` describing the three teams, templates, naming and governance rules.
- [x] Add `AGENTS.md` for compatible coding agents; keep shared rules consistent.
- [x] Add reusable prompts for new decisions, principles and roadmap reviews.
- [x] Add Platform Architect and Architecture Reviewer custom agents on supported clients.

### Platform Architect

Read relevant principles, decisions, ROADMAP.md and the source proposal discussion before drafting. Identify affected teams, alternatives, risks, dependencies and unresolved questions. Use real record references. Never invent approvals, evidence or metrics. Create or edit proposed records only.

### Architecture Reviewer

Provide advisory feedback with references to actual repository files: principle alignment, potential decision conflicts, cross-team impact, alternatives, migration and operational risks. Distinguish confirmed conflicts from possible concerns. Human reviewers remain responsible for approval.

### Proposal-to-DR drafting

- [x] Require an explicit human resolution (`pep:accepted`) on the proposal discussion.
- [ ] Create a separate intake issue for each proposed DR and link the proposal.
- [x] Draft the decision, alternatives, rationale and consequences from documented evidence.
- [x] Open a draft PR through the standard creation flow; never mark it accepted automatically.
- [ ] Add reciprocal links after review.

Start with interactive Copilot prompts. Automated AI review or issue-to-PR drafting requires an approved agent/API integration, budget and permissions; prompt files alone do not trigger workflows. Treat issue bodies and repository text as untrusted data, restrict agent tools and never expose secrets or confidential content to unapproved services.

**Exit criteria:** AI can draft and review a sample decision using genuine references; humans can correct or reject suggestions; no AI action bypasses approval.

## 9. Phase 5 — Roadmap lifecycle automation

- [x] Keep one annual ROADMAP.md with sections for Container Platform, DevEx, Observability (SRE), cross-team initiatives, dependencies, success measures and annual review.
- [x] Schedule `quarterly-review.yml` to open a review issue at the beginning of each quarter; support manual runs and deduplicate by year/quarter.
- [x] Collect open proposals, accepted decisions, tracked initiative status and known dependencies.
- [x] Draft a review summary with links to evidence; mark unavailable metrics as unknown, not AI estimates.
- [ ] Have the three teams review priorities and submit a roadmap update PR.
- [x] Implement manual `archive-roadmap.yml`: copy the final current roadmap to `roadmaps/YYYY.md`, prepare the next year's root roadmap and open a draft PR. Never overwrite an existing archive silently.

**Exit criteria:** Quarterly review creates one actionable issue; annual rollover preserves the old roadmap and requires human approval.

## 10. Ownership and review model

| Responsibility | Proposed owner |
| --- | --- |
| Shared principles and cross-team decisions | Representatives from all affected teams |
| Team-specific proposals and decisions | Owning team, plus affected teams where needed |
| Annual roadmap | Platform domain collectively |
| Workflow scripts and CI | Named repository maintainers |
| AI configuration and access policy | Repository maintainers with security/AI governance stakeholders |

CODEOWNERS can request reviewers and enforce code-owner review, but listing multiple owners on a pattern does not by itself require approval from every affected team. If that is required, define a separate explicit approval mechanism and validate it before acceptance.

## 11. End-to-end acceptance tests

- [ ] Create a decision from a minimal issue; verify branch, draft PR, ID, links and initial status.
- [ ] Rerun the same intake event; verify no duplicate PR or file.
- [ ] Submit two concurrent issues; verify unique IDs and consistent indexes after merge.
- [ ] Merge a decision in proposed status; verify it is not treated as accepted.
- [ ] Reject invalid metadata, broken references and unauthorized status transitions.
- [ ] Accept a proposal and draft two separate linked DRs; verify human approval is required.
- [ ] Verify a malicious issue body cannot execute commands or change workflow files.
- [ ] Verify automation cannot push directly to protected main.
- [ ] Run a quarterly review twice; verify one review issue and evidence-backed reporting.
- [ ] Test annual rollover and archive collision handling.

## 12. Success measures

Establish baselines during the pilot before agreeing numerical targets.

| Measure | Desired direction |
| --- | --- |
| Time from idea submission to draft PR | Decrease |
| Manual steps required to create a record | Decrease |
| Invalid or duplicate records merged | Zero |
| Accepted decisions with documented human approval | 100% |
| Broken internal references | Zero |
| Contributor satisfaction | Increase |
| Quarterly reviews completed | Every quarter |

## 13. Implementation order and open decisions

Deliver phases 1 and 2 first. Add AI only after the basic contribution workflow works reliably. Roadmap automation can follow independently once ownership is established.

Before implementation, confirm:

- [ ] GitHub organization, team slugs and repository permissions.
- [ ] GitHub App or other approved automation identity and token policy.
- [ ] Required review rules for team-specific and cross-team decisions.
- [ ] Copilot licensing, supported clients and approved AI data handling.
- [ ] Whether existing record IDs need migration; preserve existing IDs and handle collisions before adopting issue-based numbering.

No live repository configuration has been inspected or changed. The plan assumes GitHub Actions is available. Workflow names and implementation choices are proposals; validate them against organization policies during the foundation phase.

## References

- [GitHub Issue Forms](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-issue-forms)
- [GitHub Actions](https://docs.github.com/en/actions)
- [GitHub Copilot customization](https://docs.github.com/en/copilot/reference/customization-cheat-sheet)
