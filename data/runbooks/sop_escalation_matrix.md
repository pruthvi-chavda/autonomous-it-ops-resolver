# SOP-008: Incident Escalation Matrix & Fallback Policy

## Trigger & Scope
Applies whenever an incoming ticket cannot be safely diagnosed or resolved using SOP-001 through SOP-007, when database evidence is missing or ambiguous, or when a safety circuit-breaker triggers.

## Mandatory Diagnostics
Before escalating, confirm that the agent has attempted:
1. At least one runbook retrieval pass (`runbook_agent`) for relevant internal SOPs.
2. At least one read-only SQL check (`sql_agent`) against `tickets`, `servers`, `service_logs`, or `users` where applicable.

## Approval & HITL Policy
- **Never guess an undocumented fix** or rely on general pre-training assumptions when no internal SOP covers the issue.
- **Never execute a mutating tool** (`restart_server`, `reset_user_password`) if the target `server_id` or `user_id` is ambiguous.

## Mandatory Escalation Conditions
Set `status = 'escalated'` via `update_ticket_status` and hand off to the appropriate L3 team when any of the following occur:
1. **Out-of-Scope / Unknown Issue:** Hardware/disk failures, billing/HR requests, laptop procurement, or unknown error codes not covered by any SOP.
2. **Ambiguous Target:** Ticket mentions a vague service or environment and SQL returns 2 or more matching servers with no way to confirm which one is affected.
3. **Rejected HITL Approval:** Human reviewer clicks Reject on any `proposed_action`. Do not retry or work around the rejection.
4. **Loop Circuit-Breaker:** `step_count` reaches the maximum limit (`8`) or CRAG/SQL retry limits are exhausted without verifiable evidence.

## Resolution Steps
1. Compile all verified SQL facts, checked SOPs, and the exact reason resolution stopped.
2. Call `update_ticket_status(ticket_id, 'escalated', resolution_notes)` with the target L3 team (`L3 Infrastructure`, `L3 Security`, or `L3 DBA`).