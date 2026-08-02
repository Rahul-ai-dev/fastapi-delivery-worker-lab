# Security policy

## Scope

This repository is an educational reliability reference, not a hosted service or a
production deployment. It contains no valid production credentials, customer data,
or private infrastructure endpoints.

Security-relevant issues include bypassing the completion token-and-state guard,
exposing a raw completion token after the winning claim, cross-tenant idempotency
collisions, unsafe migration behavior, or a vulnerable runtime dependency.

## Reporting

After publication, report a suspected vulnerability through the repository's private
GitHub security-advisory form. Do not publish secrets, exploit payloads, or private
third-party data in an issue.

## Supported version

Only the latest commit on the default branch is maintained. No deployment or response
SLA is promised for this reference project.
