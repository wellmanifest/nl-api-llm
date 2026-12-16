# Ticket 018: Resolve MCP registry tool aliases and reject conflicting target names

- **ID**: ticket-018
- **Owner**: agent:codex
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION to improve and validate communication standards and request independent review. No execution rights or schema migration are granted.

## Acceptance criteria

- [x] AC-01: Accept either MCP name or tool without changing the source dialect. Reject invalid or conflicting targets and non-boolean hints.
- [x] AC-02: Check round trips and inert plan bindings against both dialects and verify that target changes invalidate existing digests.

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
| Estimated effort | 47 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->

## Verification

Preserve the tool or name spelling when reading and exporting MCP bindings. Validate optional hints and recheck modified targets before inert compilation. No schema or authorization change. All 42 local tests passed with the shared Dockuri runtime installed. Checked three PortalHub MCP fixtures and 38 Koru bindings for round-trip preservation.
