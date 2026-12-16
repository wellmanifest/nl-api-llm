# Ticket 020: Require boolean readOnly on imported registry endpoints

- **ID**: ticket-020
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-16

## Goal and scope

Align ApiRegistry.from_dict with the existing registry schema and cover the import contract across protocol bindings.

SESSION_EXECUTION_AUTHORIZATION: User explicitly authorized repairing the reference parser after the Semcod pilots.

## Acceptance criteria

- [x] AC-01: Imported endpoints must explicitly provide a boolean readOnly. Missing and malformed values are rejected.
- [x] AC-02: Both true and false survive import. Existing protocol and menu tests pass with explicit declarations.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 48/100 |
| Complexity | M |
| Estimated effort | 50 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
