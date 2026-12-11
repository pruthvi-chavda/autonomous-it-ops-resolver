# SOP-003: Out-of-Memory (OOM) CrashLoop Mitigation

## Trigger & Scope
Applies to tickets or alerts involving `ERR_OOM_KILLED`, container crashes, or servers with sustained `memory_pct > 90`.

## Mandatory Diagnostics
1. Query `servers` for `server_id`, `environment` (`prod` vs. `staging`), `status`, `cpu_pct`, and `memory_pct`.
2. Query `service_logs` for `error_code = 'ERR_OOM_KILLED'` and count how many times it occurred in the last 24 hours.
3. Run the read-only MCP tool `check_server_health(server_id)` to verify current process state.

## Approval & HITL Policy
- **Staging (`environment = 'staging'`):** Auto-restart via `restart_server(server_id, ticket_id)` is permitted after diagnostics are logged. Must record the action in `audit_log`.
- **Production (`environment = 'prod'`):** Strictly requires Human-in-the-Loop (HITL) manager approval via `hitl_approval_node` before executing `restart_server`.

## Resolution Steps
1. Confirm `ERR_OOM_KILLED` or `memory_pct > 90` from `servers` and `service_logs`.
2. If `environment = 'prod'`, populate `proposed_action` and pause at `hitl_approval_node`.
3. After approval (or directly for `staging`), call `restart_server(server_id, ticket_id)` to clear leaked memory and restore `status = 'running'`.
4. Update the ticket with `update_ticket_status(ticket_id, 'resolved', resolution_notes)` including root-cause memory metrics.

## Escalation Criteria
Escalate immediately to L3 Infrastructure On-Call (`status = 'escalated'`) if `service_logs` shows 3 or more `ERR_OOM_KILLED` events on the same server within 24 hours (indicating a persistent memory leak), or if the human reviewer rejects a `prod` restart.