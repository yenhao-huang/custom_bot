import json
import logging
from typing import Any, Dict, Optional

from lib.llm.model_interface import ModelInterface
from lib.llm.tool_definitions import FETCH_CC4_DATA_TOOL
from lib.schemas import BotRequest, BotResponse
from lib.tools.arxiv_collector import fetch_cc4_data

logger = logging.getLogger(__name__)

ARXIV_TOOLS = [FETCH_CC4_DATA_TOOL]


class ArxivBot:
    def __init__(
        self,
        model_interface: ModelInterface,
        tools_cfg: Optional[Dict[str, Any]] = None,
    ):
        self.llm = model_interface
        self.tools_cfg = tools_cfg or {}

    def run(self, request: BotRequest) -> Optional[BotResponse]:
        request_id = request.request_id or ""
        arxiv_cfg = self.tools_cfg.get("arxiv", {})

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a research assistant. "
                    "Use the fetch_cc4_data tool to search arXiv for CC-BY-4.0 papers "
                    "and answer the user's query."
                ),
            },
            {"role": "user", "content": request.query},
        ]

        # Phase 1: LLM decides which arXiv query to run
        round1 = self.llm.call(messages, tools=ARXIV_TOOLS, tool_choice="auto")
        if round1 is None:
            logger.warning("Round 1 LLM call failed for request %s", request_id)
            return None

        tool_calls = self.llm.extract_tool_calls(round1)

        # No tool call — LLM answered directly without searching
        if not tool_calls:
            return BotResponse(
                request_id=request_id,
                answer=self.llm.extract_content(round1),
                metadata={"model": self.llm.model, "platform": self.llm.platform},
            )

        # Phase 2: Execute fetch_cc4_data
        messages.append(self.llm.get_assistant_message(round1))
        raw_result = None
        total_tokens = self.llm.get_total_tokens(round1)

        for tc in tool_calls:
            if tc.function_name == "fetch_cc4_data":
                raw_result = fetch_cc4_data(
                    search_query=tc.arguments.get("search_query", ""),
                    max_results=tc.arguments.get("max_results", arxiv_cfg.get("max_results", 20)),
                    download_dir=arxiv_cfg.get("download_dir"),
                )
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.tool_call_id,
                    "content": json.dumps(raw_result, ensure_ascii=False),
                })

        # Phase 3: LLM summarises the results
        round2 = self.llm.call(messages)
        if round2 is None:
            logger.warning("Round 2 LLM call failed for request %s", request_id)
            return None

        total_tokens += self.llm.get_total_tokens(round2)

        return BotResponse(
            request_id=request_id,
            answer=self.llm.extract_content(round2),
            raw_result=raw_result,
            metadata={
                "model": self.llm.model,
                "platform": self.llm.platform,
                "total_tokens": total_tokens,
            },
        )
