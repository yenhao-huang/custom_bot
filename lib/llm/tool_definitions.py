EXECUTE_SQL_TOOL = {
    "type": "function",
    "function": {
        "name": "execute_sql",
        "description": (
            "Execute a SQL query against the specified database and return the results. "
            "Use this to answer questions about data in the database."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "sql": {
                    "type": "string",
                    "description": "The SQL query to execute. Must be a valid SELECT statement.",
                }
            },
            "required": ["sql"],
        },
    },
}

ALL_TOOLS = [EXECUTE_SQL_TOOL]
