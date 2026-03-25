import re
from pathlib import Path
from typing import Any, Dict, List

import yaml

from lib.schemas import BotRequest


class PromptManager:
    def __init__(self, prompt_config_path: str):
        self.prompt_config_path = Path(prompt_config_path)
        self._config = self._load(self.prompt_config_path)

    def _load(self, path: Path) -> Dict[str, str]:
        if not path.exists():
            raise FileNotFoundError(f"Prompt config not found: {path}")
        with path.open("r", encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}
        if "system" not in raw or "user" not in raw:
            raise ValueError(f"Prompt config must contain 'system' and 'user': {path}")
        return {"system": str(raw["system"]), "user": str(raw["user"])}

    def _safe_format(self, template: str, context: Dict[str, Any]) -> str:
        def replacer(m: re.Match) -> str:
            key = m.group(1)
            return str(context[key]) if key in context else m.group(0)
        return re.sub(r"\{(\w+)\}", replacer, template)

    def build_messages(self, request: BotRequest) -> List[Dict[str, Any]]:
        context = {
            "query": request.query,
            "db_name": request.db_name,
            "table_name": request.table_name,
            "schema_name": request.schema_name,
        }
        system = self._safe_format(self._config["system"], context)
        user = self._safe_format(self._config["user"], context)
        return [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
