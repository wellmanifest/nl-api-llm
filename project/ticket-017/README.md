# Ticket 017: Fetch full history and bind hosted governance to the event base

- **ID**: ticket-017
- **Owner**: agent:codex
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION for the communication standard, library fixes, protocol validation and independent publication.

## Acceptance criteria

- [x] AC-01: Supply full checkout history and use the exact event base on PR and push.
- [x] AC-02: Use identical comparison revisions in the shell gate and pytest and run both test locations.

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

## Verification

Repair the shallow-checkout GOV-DIFF-001 failure observed on PRs 14 and 15. Use the same verified event base in the governance check and pytest. Include both standard and tests in CI. Local checks covered the event base, manual dispatch, invalid or missing revisions and the test suite. No required check has been removed.
