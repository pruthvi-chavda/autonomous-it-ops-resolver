import sqlite3
from src.config import DB_PATH
from src.guardrails import validate_read_only_sql
import json

def get_sql_schema()->str:

    with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as conn:
        result = conn.execute('''
        SELECT sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND sql IS NOT NULL;
        ''').fetchall()
    return "\n\n".join(row[0] for row in result)



def run_read_only_sql(query:str) ->str:
    """ 
    Execute a read-only SQL query against the database 
    """

    try:
        safe_query = validate_read_only_sql(query)

    except ValueError as e:
       return f"Guardrail Error: {e}"

    with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as conn:
        conn.row_factory = sqlite3.Row

        try:
            cursor = conn.execute(safe_query)
            rows =  cursor.fetchall()
        except sqlite3.Error as e:
            return f"SQL Error:{e}"
    if not rows:
        return "No rows found."
    return json.dumps([dict(row) for row in rows], indent=2)
        

if __name__ == "__main__":
    get_schema = get_sql_schema()
    print(get_schema)
    execute_read_qury = run_read_only_sql('SELECT user_id FROM users;')
    print(execute_read_qury)
    print(run_read_only_sql("DROP TABLE tickets;"))


