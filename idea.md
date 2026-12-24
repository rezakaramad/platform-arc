# Idea: Jira Cloud integration

**Status:** idea, not planned yet

## Goal

Git stays the record of *what* was decided; Jira Cloud tracks the *work* to implement it. Sync is one-way (GitHub → Jira) with only a link stored back, to avoid sync loops.

## Mapping

| Platform ARC | Jira | When |
| --- | --- | --- |
| Accepted DR that implies work | Epic (or Feature) | DR PR merged as `accepted` |
| Roadmap initiative | Epic, or Initiative with Jira Premium | Roadmap initiative approved / roadmap PR merged |
| Principle, rejected DR, PEP | Nothing | — |

Opt-in per record, since not every DR implies work: a "Create Jira epic" checkbox in the issue form, or `jira: create` in front matter.

## Options

| Option | How | Code in this repo |
| --- | --- | --- |
| A. GitHub for Jira app | Official Atlassian app; shows PRs, branches and commits on Jira issues that mention a key (e.g. `PLAT-123`). Links only, does not create issues. | None |
| B. Jira Automation + incoming webhook | A workflow step sends a webhook when an accepted DR merges; a Jira Automation rule creates the Epic. | One `curl` step |
| C. GitHub Action → Jira REST API | Workflow creates the Epic directly with an API token, deduplicated by DR ID. | Script, secret, tests |

**Preferred:** A + B. Creation logic lives in Jira and can be changed by Jira admins without touching this repo.

## Linking back

- Optional `jira: PLAT-123` front matter field, validated by pattern `^[A-Z][A-Z0-9]+-[0-9]+$`.
- Filled in manually, or the Jira rule comments the key on the GitHub issue. Avoid a bot committing it back.

## Open questions

- Jira **Cloud** (decided).
- Is the GitHub for Jira app installed for the org?
- One Jira project per team or one shared project? Project key(s)?
- Epic or Feature; is Jira Premium (Initiatives) available?
- Should roadmap initiatives become Epics, or only DRs?
- Which fields map across (team, labels/tags, DR link, owner)?
