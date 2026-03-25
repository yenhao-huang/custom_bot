import argparse
import json
import sys
from pathlib import Path

import yaml

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from lib.bot.prompt_manager import PromptManager
from lib.bot.custom_bot import CustomBot
from lib.llm.model_interface import ModelInterface
from lib.schemas import BotRequest
from lib.tools.sql_executor import SQLExecutor


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Custom Bot (sql | arxiv | all)")
    parser.add_argument("--config", default="configs/bot_config.yml", help="Path to bot config yaml")
    parser.add_argument("--tools_config", default="configs/tools_config.yml", help="Path to tools config yaml")
    parser.add_argument("--mode", default="all", choices=["sql", "arxiv", "all"], help="Bot mode")
    parser.add_argument("--query", required=True, help="Natural language query")
    parser.add_argument("--db_name", default="", help="Database name (required for sql mode)")
    parser.add_argument("--table_name", default="", help="Table name (required for sql mode)")
    parser.add_argument("--schema_name", default="public", help="Table schema name (default: public)")
    parser.add_argument("--request_id", default=None, help="Optional request ID")
    return parser.parse_args()


def build_bot(cfg: dict, tools_cfg: dict, mode: str) -> CustomBot:
    llm_cfg = cfg["llm"]
    model_interface = ModelInterface(
        model=str(llm_cfg["model"]),
        url=str(llm_cfg["url"]),
        platform=str(llm_cfg.get("platform", "vllm")),
        temperature=float(llm_cfg.get("temperature", 0.1)),
        max_tokens=int(llm_cfg.get("max_tokens", 1024)),
        timeout=int(llm_cfg.get("timeout", 60)),
    )

    sql_executor = None
    if mode in ("sql", "all"):
        db_cfg = cfg["database"]
        db_type = db_cfg["db_type"]
        connection_params = {k: v for k, v in db_cfg.items() if k != "db_type"}
        sql_executor = SQLExecutor(db_type=db_type, connection_params=connection_params)

    prompt_manager = None
    prompts_cfg = cfg.get("prompts", {})
    prompt_path = prompts_cfg.get(mode)
    if prompt_path:
        prompt_manager = PromptManager(prompt_config_path=str(ROOT_DIR / prompt_path))

    return CustomBot(
        model_interface=model_interface,
        tools_cfg=tools_cfg,
        sql_executor=sql_executor,
        prompt_manager=prompt_manager,
        mode=mode,
    )


def main() -> None:
    args = parse_args()

    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = ROOT_DIR / config_path
    with config_path.open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    tools_config_path = Path(args.tools_config)
    if not tools_config_path.is_absolute():
        tools_config_path = ROOT_DIR / tools_config_path
    tools_cfg = {}
    if tools_config_path.exists():
        with tools_config_path.open("r", encoding="utf-8") as f:
            tools_cfg = yaml.safe_load(f) or {}

    bot = build_bot(cfg, tools_cfg, args.mode)

    request = BotRequest(
        query=args.query,
        db_name=args.db_name,
        table_name=args.table_name,
        schema_name=args.schema_name,
        request_id=args.request_id or "cli-001",
    )

    response = bot.run(request)

    if response is None:
        print("ERROR: Bot returned no response (LLM call failed).")
        sys.exit(1)

    print(f"\nAnswer:\n{response.answer}")
    if response.sql_executed:
        print(f"\nSQL executed:\n  {response.sql_executed}")
    if response.raw_result:
        print(f"\nRaw result:\n  {json.dumps(response.raw_result, ensure_ascii=False, indent=2)}")
    print(f"\nMetadata: {response.metadata}")


if __name__ == "__main__":
    main()
