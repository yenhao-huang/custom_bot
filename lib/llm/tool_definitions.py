from typing import Any, Dict, List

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


def build_fetch_cc4_data_tool(arxiv_cfg: Dict[str, Any]) -> Dict:
    max_results = int(arxiv_cfg.get("max_results", 20))
    return {
        "type": "function",
        "function": {
            "name": "fetch_cc4_data",
            "description": (
                "Search arXiv for papers that carry a Creative Commons CC-BY-4.0 license. "
                "Use arXiv query syntax: cat: for category (e.g. cat:cs.CL), "
                "ti: for title (e.g. ti:transformer), au: for author (e.g. au:Vaswani). "
                "Combine terms with +AND+, +OR+, etc."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "search_query": {
                        "type": "string",
                        "description": (
                            "arXiv search query string, e.g. 'cat:cs.LG', 'ti:diffusion', "
                            "'au:LeCun', or 'cat:cs.CL+AND+ti:retrieval'."
                        ),
                    },
                    "max_results": {
                        "type": "integer",
                        "description": f"Maximum number of arXiv entries to fetch before filtering (default {max_results}).",
                        "default": max_results,
                    },
                    "start": {
                        "type": "integer",
                        "description": "Offset index for pagination. Use to retrieve a different batch of results (default 0).",
                        "default": 0,
                    },
                },
                "required": ["search_query"],
            },
        },
    }


def build_tools(tools_cfg: Dict[str, Any], mode: str) -> List[Dict]:
    arxiv_cfg = tools_cfg.get("arxiv", {})
    fetch_cc4_tool = build_fetch_cc4_data_tool(arxiv_cfg)

    if mode == "sql":
        return [EXECUTE_SQL_TOOL]
    if mode == "arxiv":
        return [fetch_cc4_tool]
    return [EXECUTE_SQL_TOOL, fetch_cc4_tool]
