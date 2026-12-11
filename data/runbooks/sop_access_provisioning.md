# SOP-007: RBAC & System Access Provisioning

## Trigger & Scope
Applies to requests for new server SSH access, production database credentials, elevated privileges, or `admin` role upgrades (`category = 'Access'` or `'IAM'`).

## Mandatory Diagnostics
1. Query `users` to verify the requester's `user_id`, `department`, `role` (`employee`, `engineer`, `admin`), `mfa_enabled`, and `account_locked`.
2. If a specific server or service is requested, query `servers` to verify `server_id`, `environment`, and `owner_team`.

## Approval & HITL Policy
- **Zero auto-provisioning:** This system does not have an automated role-granting or IAM provisioning tool.
- Never use `reset_user_password` to grant new access or bypass RBAC checks.
- All production or `admin` access requests require explicit manager and Security/IAM sign-off outside the automated L1 resolver.

## Resolution Steps
1. Verify the requester's current `role`, `department`, and `mfa_enabled` status from `users`.
2. Confirm whether the requested resource is `staging` or `prod` from `servers`.
3. Call `update_ticket_status(ticket_id, 'escalated', resolution_notes)` summarising the verified user profile, target resource `owner_team`, and required manager approval.

## Escalation Criteria
Escalate **all** RBAC and new access provisioning requests to L2/L3 IAM Administration (`status = 'escalated'`). Explicitly flag in `resolution_notes` if `mfa_enabled = 0`, as MFA must be enabled before any elevated access can be granted.