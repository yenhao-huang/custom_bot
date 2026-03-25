import json
import logging
from typing import Any, Dict, Optional

from lib.llm.model_interface import ModelInterface
from lib.llm.tool_definitions import ALL_TOOLS
from lib.bot.prompt_manager import PromptManager
from lib.schemas import BotRequest, BotResponse
from lib.tools.sql_executor import SQLExecutor
from lib.tools.arxiv_collector import fetch_cc4_data

logger = logging.getLogger(__name__)


class SQLBot:
    def __init__(
        self,
        model_interface: ModelInterface,
        sql_executor: SQLExecutor,
        prompt_manager: PromptManager,
        tools_cfg: Optional[Dict[str, Any]] = None,
    ):
        self.llm = model_interface
        self.executor = sql_executor
        self.prompt_manager = prompt_manager
        self.tools_cfg = tools_cfg or {}

    def run(self, request: BotRequest) -> Optional[BotResponse]:
        request_id = request.request_id or ""

        # Phase 1: Build messages and call LLM with tools
        messages = self.prompt_manager.build_messages(request)
        round1 = self.llm.call(messages, tools=ALL_TOOLS, tool_choice="auto")
        if round1 is None:
            logger.warning("Round 1 LLM call failed for request %s", request_id)
            return None

        tool_calls = self.llm.extract_tool_calls(round1)

        # No tool call — LLM answered directly
        if not tool_calls:
            return BotResponse(
                request_id=request_id,
                answer=self.llm.extract_content(round1),
                metadata={"model": self.llm.model, "platform": self.llm.platform},
            )

        # Phase 2: Execute tool calls and collect results
        messages.append(self.llm.get_assistant_message(round1))
        sql_executed = None
        raw_result = None
        total_tokens = self.llm.get_total_tokens(round1)

        for tc in tool_calls:
            if tc.function_name == "execute_sql":
                sql_executed = tc.arguments.get("sql", "")
                raw_result = self.executor.execute(sql_executed)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.tool_call_id,
                    "content": json.dumps(raw_result, ensure_ascii=False),
                })
            elif tc.function_name == "fetch_cc4_data":
                arxiv_cfg = self.tools_cfg.get("arxiv", {})
                result = fetch_cc4_data(
                    search_query=tc.arguments.get("search_query", ""),
                    max_results=tc.arguments.get("max_results", arxiv_cfg.get("max_results", 20)),
                    download_dir=arxiv_cfg.get("download_dir"),
                )
                raw_result = result
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.tool_call_id,
                    "content": json.dumps(result, ensure_ascii=False),
                })

        # Phase 3: Second LLM call for natural language answer
        round2 = self.llm.call(messages)
        if round2 is None:
            logger.warning("Round 2 LLM call failed for request %s", request_id)
            return None

        total_tokens += self.llm.get_total_tokens(round2)
        final_answer = self.llm.extract_content(round2)

        return BotResponse(
            request_id=request_id,
            answer=final_answer,
            sql_executed=sql_executed,
            raw_result=raw_result,
            metadata={
                "model": self.llm.model,
                "platform": self.llm.platform,
                "total_tokens": total_tokens,
            },
        )
