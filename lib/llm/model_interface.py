import json
import logging
import time
from typing import Any, Dict, List, Optional

import requests

from lib.schemas import BotRequest, ToolCall

logger = logging.getLogger(__name__)


class ModelInterface:
    def __init__(
        self,
        model: str,
        url: str,
        platform: str = "vllm",
        temperature: float = 0.1,
        max_tokens: int = 1024,
        timeout: int = 60,
    ):
        self.model = model
        self.url = url
        self.platform = platform
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout

    def call(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: str = "auto",
    ) -> Optional[Dict[str, Any]]:
        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = tool_choice

        start = time.perf_counter()
        try:
            resp = requests.post(self.url, json=payload, timeout=self.timeout)
            resp.raise_for_status()
            response_payload = resp.json()
        except requests.Timeout:
            logger.warning("[%s] Request timed out.", self.platform)
            return None
        except requests.RequestException as exc:
            logger.warning("[%s] Request failed: %s", self.platform, exc)
            return None
        latency = time.perf_counter() - start
        logger.debug("[%s] Response in %.2fs", self.platform, latency)
        return response_payload

    def extract_tool_calls(self, response_payload: Dict[str, Any]) -> List[ToolCall]:
        message = response_payload["choices"][0]["message"]
        raw_calls = message.get("tool_calls") or []
        result = []
        for tc in raw_calls:
            result.append(
                ToolCall(
                    tool_call_id=tc["id"],
                    function_name=tc["function"]["name"],
                    arguments=json.loads(tc["function"]["arguments"]),
                )
            )
        return result

    def extract_content(self, response_payload: Dict[str, Any]) -> str:
        message = response_payload["choices"][0]["message"]
        return message.get("content") or ""

    def get_assistant_message(self, response_payload: Dict[str, Any]) -> Dict[str, Any]:
        return response_payload["choices"][0]["message"]

    def get_total_tokens(self, response_payload: Dict[str, Any]) -> int:
        usage = response_payload.get("usage") or {}
        return int(usage.get("total_tokens", 0))
