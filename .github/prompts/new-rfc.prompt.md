---
description: "Draft or refine a proposed RFC from an intake issue"
agent: Platform Architect
argument-hint: "Intake issue number"
---
Draft RFC-${input:issue:Intake issue number} for intake issue #${input:issue}.

1. Read the issue with `gh api repos/{owner}/{repo}/issues/${input:issue}` (owner/repo from `git remote get-url origin`). If it is unavailable, ask me for the title, owning team and context.
2. If `rfcs/<NNNN>-*.md` already exists (created by the create-record workflow), refine it; otherwise create it from [the RFC template](../../templates/rfc-template.md) with status `idea`.
3. Fill Summary, Motivation, Proposal, Alternatives considered, Impact on teams, Risks and mitigations and Open questions. Leave `## Resolution` as `_Pending._`.
4. Link related principles, RFCs and decisions that exist; list any conflicts under Open questions.
5. Validate as described in AGENTS.md and summarize what still needs human input.
