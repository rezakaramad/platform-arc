---
id: DR-0006
title: Use Renovate for automated dependency updates
status: proposed
created: 2026-12-24
owner: devex
teams: [container-platform, devex]
tags: []
source_issue: 6
related: []
supersedes: []
superseded_by: []
---

# DR-0006: Use Renovate for automated dependency updates

## Context

<!-- Forces at play, constraints and the originating proposal discussion if any. -->

Dependency updates (base images, Helm charts, Go/npm modules, GitHub Actions) are done manually and irregularly. Outdated dependencies delay security fixes and make upgrades larger and riskier.

Evidence: number of outdated dependencies across platform repos — *Unknown, to be measured*.

## Decision

<!-- The decision, stated in full sentences. -->

We use Renovate to open automated dependency update PRs in all platform-owned repositories.

- Shared preset in a central config repo; repos extend it.
- Patch/minor updates grouped weekly; majors as separate PRs.
- Automerge only for patch updates with passing CI.
- GitHub Actions pinned by SHA and updated by Renovate.

## Alternatives considered

## Consequences

<!-- Positive, negative and operational consequences. -->

## Approval

_Pending._

<!-- Filled in by a status-change PR: approvers (name, team), date and link to the discussion. -->
