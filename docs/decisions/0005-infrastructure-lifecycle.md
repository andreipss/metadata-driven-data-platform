# 0005 · Separate Terraform lifecycle from orchestration

## Status

Accepted

## Context

Asset retries and backfills are routine data operations. Infrastructure changes have a different review, permission and recovery model.

## Decision

Give Terraform exclusive infrastructure lifecycle ownership. Generate input maps for reusable modules with stable keys. CI can plan. An explicit approval gates production apply. Dagster owns data runs.

## Alternatives considered

Provisioning resources inside assets makes a data retry capable of changing infrastructure. Generating per-product HCL increases diff and state churn.

## Consequences

Deployment and runtime identities can be scoped independently. State bootstrap, environment ownership and protected plan handling require a deployment ADR.

## Trade-offs

New resources may need an approved deploy before the first run. Ordering and failure feedback must be visible to the product owner.
