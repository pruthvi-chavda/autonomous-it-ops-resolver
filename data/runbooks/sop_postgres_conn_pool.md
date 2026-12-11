# SOP-004: PostgreSQL Connection Pool Exhaustion

## Trigger & Scope
Applies to database timeout incidents, `503 Service Unavailable` errors, or logs containing `ERR_PG_CONN_POOL`.

## Mandatory Diagnostics
1. Query `servers` to identify the affected `server_id`, `service_name`, `environment`, `status`, and `cpu_pct`.
2. Query `service_logs` for `error_code = 'ERR_PG_CONN_POOL'` and inspect the latest `ERROR` / `CRITICAL` messages.
3. Run the read-only MCP tool `check_server_health(server_id)` to confirm whether the application service is still responsive.

## Approval & HITL Policy
- **Staging (`environment = 'staging'`):** Application service restart via `restart_server(server_id, ticket_id)` is allowed automatically to release idle/leaked connections.
- **Production (`environment = 'prod'`):** Restarting a production service to flush the connection pool is a **High-Risk Mutating Action** and strictly requires HITL approval via `hitl_approval_node`.
- **Never** execute `DROP`, `DELETE`, or schema-level database commands to resolve pool exhaustion.

## Resolution Steps
1. Verify `ERR_PG_CONN_POOL` in `service_logs` and check `servers.environment`.
2. If `environment = 'prod'`, populate `proposed_action` and pause for HITL approval.
3. Once approved (or directly for `staging`), call `restart_server(server_id, ticket_id)` to clear leaked connections and log the entry in `audit_log`.
4. Update the ticket to `resolved` via `update_ticket_status`, and note a follow-up recommendation for the DBA team to audit connection pool limits.

## Escalation Criteria
Escalate to L3 Database Reliability Engineering (`status = 'escalated'`) if the reviewer rejects the restart, if multiple `prod` servers report `ERR_PG_CONN_POOL` simultaneously, or if the error persists after a restart.