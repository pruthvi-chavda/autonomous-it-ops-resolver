# SOP-002: Server Reboot & Service Recovery
## Trigger & Scope
Applies to degraded or crashed application servers (`status IN ('degraded',
'crashed')`) or tickets requesting a service/server restart.
## Mandatory Diagnostics
1. Query `servers` to verify `server_id`, `environment` (`prod` vs.
`staging`), `status`, `cpu_pct`, and `memory_pct`.
2. Query `service_logs` for the latest `ERROR` or `CRITICAL` entries on that
`server_id`.
3. Run the read-only MCP tool `check_server_health(server_id)` to confirm live
server state.
## Approval & HITL Policy
- **Production (`environment = 'prod'`):** All `restart_server` actions on
production servers are **P1 High-Risk** and **strictly require HITL manager
approval** before execution.
- **Staging (`environment = 'staging'`):** Reboots are permitted after
diagnostics confirm `status != 'running'` or `cpu_pct > 90`, and must still be
logged in `audit_log`.
## Resolution Steps
1. Verify server environment and recent logs.
2. If `environment = 'prod'`, populate `proposed_action` and pause at
`hitl_approval_node`.
3. Once approved, execute `restart_server(server_id, ticket_id)` to reset
status to `running`, normalise CPU/memory metrics, and record the action in
`audit_log`.
## Escalation Criteria
Escalate immediately to L3 Infrastructure On-Call if the server is in `prod`
and the reviewer rejects the reboot, or if `service_logs` shows hardware/disk
failure outside standard software restarts.