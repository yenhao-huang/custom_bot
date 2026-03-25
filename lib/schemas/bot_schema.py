from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class BotRequest:
    query: str
    db_name: str
    table_name: str
    schema_name: str = "public"
    request_id: Optional[str] = None


@dataclass
class ToolCall:
    tool_call_id: str
    function_name: str
    arguments: Dict[str, Any]


@dataclass
class ToolResult:
    tool_call_id: str
    result: Any
    error: Optional[str] = None


@dataclass
class BotResponse:
    request_id: str
    answer: str
    sql_executed: Optional[str] = None
    raw_result: Any = None
    metadata: Dict[str, Any] = field(default_factory=dict)
