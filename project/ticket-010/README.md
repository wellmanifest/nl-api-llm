# Ticket 010: Declare A2A and URI Bus as registry protocols with drivers, so one API manifest covers agent and bus callers

- **ID**: ticket-010
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-05

## Goal and scope

Owner request 2026-12-05: Heyasa projects must integrate at every level through one
contract (REST, CLI, MCP, A2A, URI Bus) without duplicated logic. The registry knew no A2A
or URI Bus surface, so agent-to-agent calls and `proc://` bus calls had no declaration and
drifted. This adds both protocols, the rule that every surface is generated from one
operation record, the secret-safety rule for bus logs, and lockerless as reference.

## Acceptance criteria

- [x] AC-01: Scope approved by the human owner in the session request of 2026-12-05.
- [x] AC-02: `a2a` and `uri` are accepted protocol values in the registry, the result envelope and `ProtocolType`.
- [x] AC-03: The registry schema describes the `a2a` (agentCard, skill, dataPart) and `uri` (uri, sensitivity, ephemeral, allowedRoles) surfaces.
- [x] AC-04: The specification requires one operation record per operation across surfaces and ephemeral secret-carrying bus operations, and names `A2aDriver` and `UriBusDriver`.
- [x] AC-05: Existing conformance tests still pass (`python3 -m pytest -q standard`).

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 64/100 |
| Complexity | L |
| Estimated effort | 65 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
