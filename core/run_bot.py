import argparse
import json
import sys
from pathlib import Path

import yaml

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from lib.bot.prompt_manager import PromptManager
from lib.bot.sql_bot import SQLBot
from lib.llm.model_interface import ModelInterface
from lib.schemas import BotRequest
from lib.tools.sql_executor import SQLExecutor


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="SQL Executer Bot")
    parser.add_argument("--config", default="configs/bot_config.yml", help="Path to bot config yaml")
    parser.add_argument("--query", required=True, help="Natural language query")
    parser.add_argument("--db_name", required=True, help="Database name (for context)")
    parser.add_argument("--table_name", required=True, help="Table name (for context)")
    parser.add_argument("--request_id", default=None, help="Optional request ID")
    return parser.parse_args()


def build_bot(cfg: dict) -> SQLBot:
    llm_cfg = cfg["llm"]
    db_cfg = cfg["database"]
    prompt_cfg = cfg["prompts"]

    prompt_manager = PromptManager(prompt_config_path=str(prompt_cfg["config_path"]))

    db_type = db_cfg["db_type"]
    connection_params = {k: v for k, v in db_cfg.items() if k != "db_type"}
    sql_executor = SQLExecutor(db_type=db_type, connection_params=connection_params)

    model_interface = ModelInterface(
        model=str(llm_cfg["model"]),
        url=str(llm_cfg["url"]),
        platform=str(llm_cfg.get("platform", "vllm")),
        temperature=float(llm_cfg.get("temperature", 0.1)),
        max_tokens=int(llm_cfg.get("max_tokens", 1024)),
        timeout=int(llm_cfg.get("timeout", 60)),
    )

    return SQLBot(
        model_interface=model_interface,
        sql_executor=sql_executor,
        prompt_manager=prompt_manager,
    )


def main() -> None:
    args = parse_args()

    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = ROOT_DIR / config_path

    with config_path.open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    bot = build_bot(cfg)

    request = BotRequest(
        query=args.query,
        db_name=args.db_name,
        table_name=args.table_name,
        request_id=args.request_id or "cli-001",
    )

    response = bot.run(request)

    if response is None:
        print("ERROR: Bot returned no response (LLM call failed).")
        sys.exit(1)

    print(f"\nAnswer: {response.answer}")
    print(f"\nSQL executed:\n  {response.sql_executed}")
    print(f"\nRaw result:\n  {json.dumps(response.raw_result, ensure_ascii=False, indent=2)}")
    print(f"\nMetadata: {response.metadata}")


if __name__ == "__main__":
    main()
