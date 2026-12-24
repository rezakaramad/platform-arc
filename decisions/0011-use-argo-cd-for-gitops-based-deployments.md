---
id: DR-0011
title: Use Argo CD for GitOps-based deployments
status: accepted
created: 2026-12-24
owner: container-platform
teams: [container-platform, devex, site-reliability-engineering-sre]
tags: [gitops, deployment, kubernetes]
source_issue: 11
related: []
supersedes: []
superseded_by: []
---

# DR-0011: Use Argo CD for GitOps-based deployments

## Context

<!-- Forces at play, constraints and the originating proposal discussion if any. -->

Deployments to Kubernetes are done by a mix of CI pipeline `kubectl`/`helm` steps and manual changes. Cluster state drifts from Git, rollbacks are manual, and there is no single view of what runs where.

Evidence: number of clusters/services with drift or manual changes — *Unknown, to be measured*.

## Decision

<!-- The decision, stated in full sentences. -->

We use Argo CD as the standard GitOps controller for deploying workloads to all platform-managed Kubernetes clusters.

- Desired state lives in Git; Argo CD syncs it to clusters.
- CI builds and publishes artifacts only; it no longer deploys directly.
- One Argo CD instance per environment, managed by Container Platform.
- Applications are onboarded via ApplicationSets from service templates (DevEx).

## Alternatives considered

- **Flux:** also CNCF GitOps; lighter weight, but no built-in UI, which teams asked for.
- **Keep CI-driven deploys:** no migration cost, but drift and manual rollbacks remain.
- **Vendor CD platform:** richer features, but adds licensing cost and lock-in.

## Consequences

<!-- Positive, negative and operational consequences. -->

- **Positive:** Git is the source of truth; drift detection; one-click rollbacks; audit trail.
- **Negative:** migration effort for existing pipelines; learning curve for teams.
- **Operational:** Container Platform operates Argo CD (HA, upgrades, RBAC); SRE adds sync/health alerting; DevEx updates service templates. Migration timeline — *Unknown, to be agreed per team*.

## Approval

- Approved by: @rezakaramad (container-platform)
- Date: 2026-12-24
- Discussion: [#11](https://github.com/rezakaramad/platform-arc/issues/11)
