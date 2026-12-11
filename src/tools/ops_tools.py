from datetime import datetime, timezone
import sqlite3
from src.config import DB_PATH


def _log_audit(cursor: sqlite3.Cursor,ticket_id: str,action_type: str,target_resource: str,approved_by: str,outcome: str,) -> None:
    executed_at = datetime.now(timezone.utc).isoformat()
    cursor.execute(
        """
        INSERT INTO audit_log (
            ticket_id, action_type, target_resource, approved_by, executed_at, outcome
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (ticket_id, action_type, target_resource, approved_by, executed_at, outcome),
    )

def restart_server(server_id: str, ticket_id: str, approved_by: str = "auto") -> dict:
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute(
          "SELECT 1 FROM servers WHERE server_id = ?",
          (server_id,)
          )

        if cursor.fetchone() is None:
            return {"success": False, "message": f"Server {server_id} not found."}

        cursor.execute(
            "UPDATE servers SET STATUS = ? WHERE server_id = ?",
            ("running", server_id)
        )

        _log_audit(
            cursor=cursor,
            ticket_id=ticket_id,
            action_type="restart_server",
            target_resource=server_id,
            approved_by=approved_by,
            outcome="success",
        )
    return {"success": True, "message": f"Server {server_id} restarted successfully"}

def reset_user_password(user_id: str, ticket_id: str, approved_by: str = "human_admin") -> dict:
    with sqlite3.connect(DB_PATH) as con:
        cursor = con.cursor()
        cursor.execute(('SELECT 1 FROM users WHERE user_id = ?'),
                       (user_id,)
                       )
        if cursor.fetchone() is None :
            return {"success": False, "message": f"{user_id} not found"}

        now_utc = datetime.now(timezone.utc).isoformat()
        cursor.execute(
            "UPDATE users SET account_locked = ? , last_password_reset= ? WHERE user_id = ?",
            (0,now_utc,user_id)
        )
        _log_audit(
                cursor=cursor,
                ticket_id = ticket_id,
                action_type='reset_user_password',
                target_resource = user_id ,
                approved_by = approved_by,
                outcome="success"
            )
    return {"success": True, "message": f"{user_id} reset password successfully"}

ALLOWED_STATUSES = {"open", "awaiting_approval", "resolved", "escalated"} 

def update_ticket_status(ticket_id: str, new_status: str, approved_by: str = "system") -> dict:
    if new_status not in ALLOWED_STATUSES:
        return {
            "success": False,
            "message": f"Invalid status '{new_status}'. Allowed: {sorted(ALLOWED_STATUSES)}",
        }

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM tickets WHERE ticket_id = ?", (ticket_id,))
        if cursor.fetchone() is None:
            return {"success": False, "message": f"Ticket {ticket_id} not found."}

        cursor.execute(
            "UPDATE tickets SET status = ? WHERE ticket_id = ?",
            (new_status, ticket_id),
        )
        _log_audit(
            cursor=cursor,
            ticket_id=ticket_id,
            action_type="update_ticket_status",
            target_resource=ticket_id,
            approved_by=approved_by,
            outcome=f"status_changed_to_{new_status}",
        )
    return {"success": True, "message": f"Ticket {ticket_id} updated to '{new_status}'."}    


if __name__ == "__main__":
    print(restart_server("srv-stg-auth-01", "INC-1002", approved_by="test_admin"))
    print(reset_user_password("usr-001", "INC-1003", approved_by="test_admin"))
    print(update_ticket_status("INC-1002", "resolved", approved_by="test_admin"))
    print(update_ticket_status("INC-1002", "invalid_status"))  # should return success: False