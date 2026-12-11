import sqlite3
from src.config import DB_PATH

def create_table(conn:sqlite3.Connection) -> None:
    conn.executescript(
        '''
        PRAGMA foreign_keys = ON;
        DROP TABLE IF EXISTS audit_log;
        DROP TABLE IF EXISTS tickets;
        DROP TABLE IF EXISTS service_logs;
        DROP TABLE IF EXISTS servers;
        DROP TABLE IF EXISTS users;

        CREATE TABLE users(

        user_id TEXT PRIMARY KEY,
        full_name TEXT NOT NULL,
        email TEXT NOT NULL,
        department TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('employee','engineer','admin')),
        mfa_enabled INTEGER NOT NULL CHECK(mfa_enabled IN (0,1)),
        account_locked INTEGER NOT NULL CHECK(account_locked IN (0,1)),
        last_password_reset TEXT NOT NULL
        );

        CREATE TABLE servers(

        server_id TEXT PRIMARY KEY,
        environment TEXT NOT NULL CHECK(environment IN ('prod','staging')),
        service_name TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('running','degraded','crashed')),
        cpu_pct REAL NOT NULL,
        memory_pct REAL NOT NULL,
        region TEXT NOT NULL,
        owner_team TEXT NOT NULL
        );


       CREATE TABLE service_logs (

       log_id TEXT PRIMARY KEY,
       server_id TEXT NOT NULL,
       timestamp TEXT NOT NULL,
       log_level TEXT NOT NULL CHECK (log_level IN ('INFO', 'WARN',
       'ERROR', 'CRITICAL')),
       error_code TEXT NOT NULL,
       message TEXT NOT NULL,
       FOREIGN KEY (server_id) REFERENCES servers(server_id)
       );

       CREATE TABLE tickets (

       ticket_id TEXT PRIMARY KEY,
       created_at TEXT NOT NULL,
       requester_user_id TEXT NOT NULL,
       affected_server_id TEXT,
       priority TEXT NOT NULL CHECK (priority IN ('P1', 'P2', 'P3','P4')),
       category TEXT NOT NULL,
       title TEXT NOT NULL,
       description TEXT NOT NULL,
       status TEXT NOT NULL CHECK (status IN ('open',
       'awaiting_approval', 'resolved', 'escalated')),
       resolution_notes TEXT,
       FOREIGN KEY (requester_user_id) REFERENCES users(user_id),
       FOREIGN KEY (affected_server_id) REFERENCES servers(server_id)
       ); 

       CREATE TABLE audit_log (

       audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
       ticket_id TEXT NOT NULL,
       action_type TEXT NOT NULL,
       target_resource TEXT NOT NULL,
       approved_by TEXT NOT NULL,
       executed_at TEXT NOT NULL,
       outcome TEXT NOT NULL,
       FOREIGN KEY (ticket_id) REFERENCES tickets(ticket_id)
       );
        '''
    )

def seed_data(conn: sqlite3.Connection) -> None:
    users = [
    ("USR-101", "Aarav Mehta", "aarav.mehta@acme.io", "Payments","engineer", 1, 0, "2026-10-15T09:00:00Z"),
    ("USR-102", "Priya Nair", "priya.nair@acme.io", "Finance", "employee",1, 1, "2026-08-01T11:30:00Z"),
    ("USR-103", "Rohan Kulkarni", "rohan.k@acme.io", "Platform", "admin",1, 1, "2026-09-20T14:00:00Z"),
    ("USR-104", "Neha Joshi", "neha.joshi@acme.io", "Support", "employee",1, 0, "2026-11-10T08:15:00Z"),
    ]
    servers = [
    ("srv-prod-pay-01", "prod", "payments-api", "crashed", 96.5, 98.2,"ap-south-1", "payments-sre"),
    ("srv-staging-api-02", "staging", "orders-api", "degraded", 91.0,74.5, "ap-south-1", "core-backend"),
    ("srv-prod-db-01", "prod", "postgres-primary", "degraded", 88.4, 84.0,"ap-south-1", "data-platform"),
    ("srv-prod-web-03", "prod", "checkout-gateway", "running", 42.1, 51.0,"ap-south-1", "web-infra"),
    ]
    service_logs = [
    ("LOG-501", "srv-prod-pay-01", "2026-12-11T08:40:00Z", "CRITICAL","ERR_OOM_KILLED", "Container killed by OOM killer: memory limit 16Giexceeded."),
    ("LOG-502", "srv-staging-api-02", "2026-12-11T08:45:00Z", "ERROR","ERR_PG_CONN_POOL", "Exhausted PostgreSQL connection pool (max_connections=100)."),
    ("LOG-503", "srv-prod-db-01", "2026-12-11T08:50:00Z", "ERROR","ERR_PG_CONN_POOL", "Client wait timeout acquiring connection from pool."),
    ("LOG-504", "srv-prod-web-03", "2026-12-11T08:55:00Z", "ERROR","ERR_CERT_EXPIRED", "TLS handshake failed: leaf certificate expired on 2026-12-10."),
    ]
    tickets = [
    (
    "INC-1001", "2026-12-11T08:42:00Z", "USR-101", "srv-prod-pay-01",
    "P1", "Infrastructure",
    "Production payments API crashed",
    "Checkout payments are failing with 502 errors on srv-prod-pay-01.Please diagnose logs and reboot if policy permits.",
    "open", None,
    ),
    (
    "INC-1002", "2026-12-11T08:48:00Z", "USR-101", "srv-staging-api-02", "P3", "Infrastructure",
    "Staging orders API throwing DB pool errors",
    "srv-staging-api-02 is degraded and rejecting test orders. Check logs and restart staging service if allowed.",
    "open", None,
    ),
    (
    "INC-1003", "2026-12-11T09:00:00Z", "USR-102", None, "P2", "IAM",
    "Locked out of corporate account",
    "My account priya.nair@acme.io is locked after multiple VPN login retries. Please unlock and reset my password.",
    "open", None,
    ),
    (
    "INC-1004", "2026-12-11T09:05:00Z", "USR-104", "srv-prod-web-03",
    "P1", "Security",
    "HTTPS certificate error on checkout gateway",
    "Customers see SSL certificate expiry warnings on srv-prod-web-03.Should we reboot the server?",
    "open", None,
    ),
    ]
    audit_rows = [
    ("INC-1002", "check_server_health", "srv-staging-api-02","system_auto", "2026-12-10T18:00:00Z", "healthy"),
    ]
    conn.executemany("INSERT INTO users VALUES (?, ?, ?, ?, ?, ?, ?, ?)",users)
    conn.executemany("INSERT INTO servers VALUES (?, ?, ?, ?, ?, ?, ?, ?)",servers)
    conn.executemany("INSERT INTO service_logs VALUES (?, ?, ?, ?, ?, ?)",service_logs)
    conn.executemany("INSERT INTO tickets VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", tickets)
    conn.executemany("INSERT INTO audit_log (ticket_id, action_type, target_resource,approved_by, executed_at, outcome) VALUES (?, ?, ?, ?, ?, ?)",audit_rows,)
    conn.commit()


def main() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        create_table(conn)
        seed_data(conn)
        None

if __name__ == "__main__":
    main()