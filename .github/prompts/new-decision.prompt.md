---
description: "Draft a proposed Decision Record, optionally from a resolved RFC"
agent: Platform Architect
argument-hint: "Intake issue number (and source RFC ID, if any)"
---
Draft DR-${input:issue:Intake issue number for this decision} for intake issue #${input:issue}. Source RFC (optional): ${input:rfc:e.g. RFC-0042, or leave empty}.

1. Read the issue with `gh api repos/{owner}/{repo}/issues/${input:issue}` (owner/repo from `git remote get-url origin`). If it is unavailable, ask me for the title, owning team and context.
2. If a source RFC is given, stop unless its status is `accepted` and its `## Resolution` documents the human decision. Draft only from what the RFC and its linked discussion actually say.
3. If `decisions/<NNNN>-*.md` exists, refine it; otherwise create it from [the decision template](../../templates/decision-template.md) with status `proposed`. Add the RFC to `related`.
4. Fill Context, Decision, Alternatives considered and Consequences. Leave `## Approval` as `_Pending._`.
5. If this replaces an accepted DR, set `supersedes` here and propose `superseded_by` + status `superseded` on the old DR, without touching its rationale.
6. Validate as described in AGENTS.md. One decision per issue: if the RFC implies more decisions, list them so I can open separate intake issues.
