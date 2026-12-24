---
description: "Review ROADMAP.md against current RFCs and decisions for a quarterly review"
agent: Architecture Reviewer
argument-hint: "Quarter, e.g. 2027-Q1"
---
Prepare a quarterly review of [ROADMAP.md](../../ROADMAP.md) for ${input:quarter:Quarter, e.g. 2027-Q1}.

1. Read ROADMAP.md, all RFCs and all decisions.
2. For each roadmap initiative, report linked records and their status. Flag initiatives with no linked record.
3. List RFCs in `in-review` or `deferred`, and accepted decisions not yet reflected in the roadmap.
4. List cross-team dependencies and conflicts between team sections.
5. For success measures, report only values backed by a linked source; otherwise write `Unknown`. Do not estimate.

Output a Markdown summary with sections: Initiatives, Open RFCs, Decisions not on roadmap, Dependencies and conflicts, Success measures, Questions for the teams. Do not edit any files.
