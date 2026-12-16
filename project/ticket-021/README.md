# Ticket 021: Keep registry effects and confirmation constraints across CLI projections

- **ID**: ticket-021
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-16

## Goal and scope

Preserve optional ApiFit policy fields in registry serialization and check their consistency in the executable profile and adapter.

SESSION_EXECUTION_AUTHORIZATION: User authorized parser fixes and Semcod conformance pilots. Round-trip testing exposed lost confirmation and effect fields.

## Acceptance criteria

- [x] AC-01: Registry projections retain optional effects and confirmation fields, reject malformed declarations and preserve legacy contract digests.
- [x] AC-02: Cross-surface and semantic validation reject conflicting declarations. The host retains authority and approval responsibilities.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 60/100 |
| Complexity | L |
| Estimated effort | 66 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
