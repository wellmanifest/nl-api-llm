# Ticket 011: Name the PHP CLI as the lockerless command in the reference implementation

- **ID**: ticket-011
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-05

## Goal and scope

Owner decision 2026-12-05 in lockerless: the only `lockerless` command is the PHP CLI in
`lockerless-com/packages/cli` (CLI, MCP stdio, login, `lockerless import`); `lockerless-py` is a
Python library (contract client, A2A, URI Bus handlers used by urtlog, `lockerless-scan`).
§3 still named lockerless-py as the CLI shell and MCP owner; this ticket corrects that line.

## Acceptance criteria

- [x] AC-01: Requested by the owner on 2026-12-05 (decision quoted above).
- [x] AC-02: §3 names the PHP CLI as owner of the `lockerless` command and MCP tools, lockerless-py as the URI Bus library, and `lockerless import` as the single import door.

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
| Estimated effort | 44 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
