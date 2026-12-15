import sqlite3
from fastmcp import FastMCP
from src.config import DB_PATH

mcp = FastMCP("it-ops-telemetry")

@mcp.tool
def check_server_health(server_id: str) -> dict:
    """Return live health telemetry for a server_id from it_ops.db."""
    with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT status, environment, cpu_pct, memory_pct FROM servers WHERE server_id = ?",
            (server_id,),
        )
        row = cursor.fetchone()

    if row is None:
        return {"found": False, "server_id": server_id, "message": "Server not found."}

    return {
        "found": True,
        "server_id": server_id,
        "status": row[0],
        "environment": row[1],
        "cpu_pct": row[2],
        "memory_pct": row[3],
    }

if __name__ == "__main__":
    mcp.run(transport="http", host="127.0.0.1", port=8001)