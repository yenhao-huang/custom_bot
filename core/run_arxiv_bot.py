import argparse
import json
import sys
from pathlib import Path

import yaml

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from lib.bot.arxiv_bot import ArxivBot
from lib.llm.model_interface import ModelInterface
from lib.schemas import BotRequest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ArXiv CC-BY-4.0 Fetcher Bot")
    parser.add_argument("--config", default="configs/bot_config.yml", help="Path to bot config yaml")
    parser.add_argument("--tools_config", default="configs/tools_config.yml", help="Path to tools config yaml")
    parser.add_argument("--query", required=True, help="Natural language query, e.g. 'find recent papers on RAG'")
    parser.add_argument("--request_id", default=None, help="Optional request ID")
    return parser.parse_args()


def build_bot(cfg: dict, tools_cfg: dict) -> ArxivBot:
    llm_cfg = cfg["llm"]
    model_interface = ModelInterface(
        model=str(llm_cfg["model"]),
        url=str(llm_cfg["url"]),
        platform=str(llm_cfg.get("platform", "vllm")),
        temperature=float(llm_cfg.get("temperature", 0.1)),
        max_tokens=int(llm_cfg.get("max_tokens", 1024)),
        timeout=int(llm_cfg.get("timeout", 60)),
    )
    return ArxivBot(model_interface=model_interface, tools_cfg=tools_cfg)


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

    bot = build_bot(cfg, tools_cfg)

    request = BotRequest(
        query=args.query,
        db_name="",
        table_name="",
        request_id=args.request_id or "arxiv-001",
    )

    response = bot.run(request)

    if response is None:
        print("ERROR: Bot returned no response (LLM call failed).")
        sys.exit(1)

    print(f"\nAnswer:\n{response.answer}")
    if response.raw_result:
        count = response.raw_result.get("count", 0)
        fetched = response.raw_result.get("fetched", 0)
        downloaded = response.raw_result.get("downloaded")
        failed = response.raw_result.get("failed")
        print(f"\nCC-BY-4.0 papers found: {count} / {fetched} fetched")
        if downloaded is not None:
            print(f"Downloaded: {downloaded}, Failed: {failed}")
        print(f"\nPapers (raw):\n{json.dumps(response.raw_result.get('papers', []), ensure_ascii=False, indent=2)}")
    print(f"\nMetadata: {response.metadata}")


if __name__ == "__main__":
    main()
