# ADR 0001: Local-first, read-only analysis

- Status: Accepted
- Date: 2026-12-28

## Context

Repository analysis can expose private source code. The first milestone should be
simple to run and should not require uploading code to an external service.

## Decision

The initial scanner runs locally, has no runtime third-party dependencies, and never
writes into the repository it analyzes.

## Consequences

- Users retain control of their source code.
- The first release is easy to install and test.
- Advanced parsing and reporting can be added behind the same application workflow.
