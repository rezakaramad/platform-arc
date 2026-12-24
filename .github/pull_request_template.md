## Summary

<!-- What does this PR change? -->

Closes #<!-- intake issue -->

## Type

- [ ] New record (decision / principle)
- [ ] Status change on an existing record (supersede / deprecate)
- [ ] Content update / correction
- [ ] Roadmap update
- [ ] Tooling (scripts, schemas, workflows)

## Checklist

- [ ] `python scripts/validate_records.py --base-ref origin/main` passes locally
- [ ] Affected teams are listed and requested as reviewers
- [ ] Before merging: `status` is `accepted` or `rejected`, and `## Approval` says who decided, when and where
- [ ] `python scripts/generate_indexes.py` run after any status change
- [ ] Accepted decision rationale is not rewritten; material changes use a new superseding DR
