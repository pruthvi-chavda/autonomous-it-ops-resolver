# SOP-006: VPN Authentication & MFA Lockout Recovery

## Trigger & Scope
Applies to remote-access failures, repeated 2FA/OTP rejections, or incidents referencing `ERR_VPN_MFA_FAIL` (`category = 'IAM'` or `'Network'`).

## Mandatory Diagnostics
1. Query `users` using the ticket's `requester_user_id` or email to inspect `user_id`, `role`, `mfa_enabled`, `account_locked`, and `last_password_reset`.
2. Query `service_logs` (if a VPN gateway `server_id` is linked) for `error_code = 'ERR_VPN_MFA_FAIL'` to distinguish an individual lockout from a gateway outage.

## Approval & HITL Policy
- Unlocking a locked VPN/SSO account via `reset_user_password(user_id, ticket_id)` is a **High-Risk Mutating Action** and **always requires HITL approval** via `hitl_approval_node`.
- If `role = 'admin'`, explicitly flag `HIGH PRIVILEGE ADMIN ACCOUNT` in `proposed_action`.

## Resolution Steps
1. Verify the user exists in `users` and check whether `account_locked = 1`.
2. If `account_locked = 1` and `mfa_enabled = 1`, populate `proposed_action` for `reset_user_password(user_id, ticket_id)` and pause at `hitl_approval_node`.
3. Upon approval, execute `reset_user_password`, confirm the `audit_log` entry, and instruct the user in `resolution_notes` to reconnect to VPN and flush local DNS cache if needed.
4. Close the ticket with `update_ticket_status(ticket_id, 'resolved', resolution_notes)`.

## Escalation Criteria
Escalate to L3 Network/Security On-Call (`status = 'escalated'`) if `mfa_enabled = 0` (user needs fresh MFA enrolment), if the user is not found in `users`, if 3+ users report `ERR_VPN_MFA_FAIL` at the same time (gateway outage), or if HITL approval is rejected.