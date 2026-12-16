# Ticket 016: Preserve and validate MCP URI and A2A bindings in API registries

- **ID**: ticket-016
- **Owner**: agent:codex
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION for the communication standard, library fixes, protocol validation and independent publication.

## Acceptance criteria

- [x] AC-01: Preserve MCP, URI and A2A bindings and optional typed fields across registry round trips.
- [x] AC-02: Reject malformed bindings. Include them in digests and compile inert records without executing drivers.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 56/100 |
| Complexity | M |
| Estimated effort | 50 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->

## Verification

The reference library now retains and validates transport bindings, omits absent optional objects from schema output, and accounts for changes in the target when compiling inert plans. Discovery-only records require an explicit binding before compilation. All 28 tests passed with the local Dockuri reference runtime, including JSON Schema validation and round trips. The normative schema is unchanged.
