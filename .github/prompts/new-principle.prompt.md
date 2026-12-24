---
description: "Draft a proposed architecture principle from an intake issue"
agent: Platform Architect
argument-hint: "Intake issue number"
---
Draft AP-${input:issue:Intake issue number} for intake issue #${input:issue}.

1. Read the issue with `gh api repos/{owner}/{repo}/issues/${input:issue}` (owner/repo from `git remote get-url origin`). If it is unavailable, ask me for the title, owning team and context.
2. Read all existing principles first. If the proposal overlaps or contradicts one, say so and stop for my input.
3. If `principles/<NNNN>-*.md` exists, refine it; otherwise create it from [the principle template](../../templates/principle-template.md) with status `proposed`.
4. Write a one- or two-sentence Statement, the Rationale, and concrete Implications for each affected team. Leave `## Approval` as `_Pending._`.
5. Validate as described in AGENTS.md.
