---
description: "Draft a proposed Decision Record, optionally from an accepted Platform Enhancement Proposal"
agent: Platform Architect
argument-hint: "Intake issue number (and source proposal discussion number, if any)"
---
Draft DR-${input:issue:Intake issue number for this decision} for intake issue #${input:issue}. Source proposal discussion (optional): ${input:discussion:discussion number, or leave empty}.

1. Read the issue with `gh api repos/{owner}/{repo}/issues/${input:issue}` (owner/repo from `git remote get-url origin`). If it is unavailable, ask me for the title, owning team and context.
2. If a source discussion is given, read its body, comments and labels with `gh api graphql`. Stop unless it is labelled `pep:accepted`. Draft only from what the discussion actually says.
3. If `decisions/<NNNN>-*.md` exists, refine it; otherwise create it from [the decision template](../../templates/decision-template.md) with status `proposed`. Set `source_discussion` to the discussion URL.
4. Fill Context, Decision, Alternatives considered and Consequences. Leave `## Approval` as `_Pending._`.
5. If this replaces an accepted DR, set `supersedes` here and propose `superseded_by` + status `superseded` on the old DR, without touching its rationale.
6. Validate as described in AGENTS.md. One decision per issue: if the proposal implies more decisions, list them so I can open separate intake issues.
