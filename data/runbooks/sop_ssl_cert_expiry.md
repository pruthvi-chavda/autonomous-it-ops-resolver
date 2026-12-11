# SOP-005: SSL/TLS Certificate Expiry Policy

## Trigger & Scope
Applies to HTTPS handshake failures, browser security warnings, API TLS errors, or logs containing `ERR_CERT_EXPIRED`.

## Mandatory Diagnostics
1. Query `servers` to verify `server_id`, `service_name`, `environment`, `region`, and `owner_team`.
2. Query `service_logs` for `error_code = 'ERR_CERT_EXPIRED'` and capture the exact error message and timestamp.
3. Run `check_server_health(server_id)` to confirm whether the underlying server is otherwise healthy.

## Approval & HITL Policy
- **Do NOT reboot or restart the server.** Restarting a server does not renew an expired SSL/TLS certificate and causes unnecessary downtime.
- **No automated mutation tool exists for certificate rotation.** Do not call `restart_server` or `reset_user_password`.

## Resolution Steps
1. Confirm `ERR_CERT_EXPIRED` in `service_logs` and identify the server's `owner_team` and `environment`.
2. Document the affected `server_id`, `service_name`, and log timestamp.
3. Call `update_ticket_status(ticket_id, 'escalated', resolution_notes)` routing the incident to L3 SecOps / Platform Engineering for certificate renewal and deployment.

## Escalation Criteria
**100% of verified `ERR_CERT_EXPIRED` incidents must be escalated immediately** (`status = 'escalated'`). Mark as P1 urgent in `resolution_notes` if `environment = 'prod'`.