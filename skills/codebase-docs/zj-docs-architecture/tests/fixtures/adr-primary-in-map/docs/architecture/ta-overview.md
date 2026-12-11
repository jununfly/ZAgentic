---
doc-kind: architecture-overview
authority: primary
authority-id: architecture.overview.system
---

## Question

What is the system boundary and how do readers navigate it?

## Scope

The running service and its public API.

## Boundaries

Third-party payment processing is external.

## System boundary

The service accepts requests and returns responses.

## Major parts

The request handler and the catalog module.

## Source map

- `../../src/catalog.py`

## Related authority

- ADR 0001 is the durable decision authority, bound as `role: primary` in the map.
