# SOP-001: User Account Unlock & Password Reset
## Trigger & Scope
Applies to tickets involving locked accounts, expired credentials, repeated login failures, or MFA lockouts
(`category = 'IAM'`).
## Mandatory Diagnostics
Before proposing any reset, the agent must query the `users` table in `it_ops.db` to verify:
- `user_id`, `email`, and `role` (`employee`, `engineer`, or `admin`)
- `account_locked` status (`1` = locked, `0` = active)
- `mfa_enabled` and `last_password_reset` timestamp
## Approval & HITL Policy
- **All password resets and account unlocks are High-Risk Mutating Actions.**
- Every `reset_user_password` call **requires explicit Human-in-the-Loop (HITL) approval** via
`hitl_approval_node` before execution.
- If `role = 'admin'`, the approval request must explicitly flag `HIGH PRIVILEGE ADMIN ACCOUNT` and
require Security/IT Manager sign-off.
- Never reset credentials for a user whose `user_id` or `email` cannot be verified in the `users` table.
## Resolution Steps
1. Confirm identity and lock state from `users`.
2. Propose `reset_user_password(user_id, ticket_id)` and pause for HITL approval.
3. Upon approval, unlock the account, update `last_password_reset`, and write an entry to `audit_log`.
4. Close the ticket with status `resolved`.
## Escalation Criteria
Escalate to L3 Security On-Call (`status = 'escalated'`) if the user does not exist in `users`, if `mfa_enabled =
0` on an `admin` account, or if the human reviewer rejects the reset.
