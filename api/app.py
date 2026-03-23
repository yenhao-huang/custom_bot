import sys
from pathlib import Path

import yaml
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core.run_bot import build_bot
from lib.schemas import BotRequest

CONFIG_PATH = ROOT_DIR / "configs" / "bot_config.yml"

with CONFIG_PATH.open("r", encoding="utf-8") as f:
    _cfg = yaml.safe_load(f)

bot = build_bot(_cfg)

app = FastAPI(title="SQL Executer Bot")


class QueryRequest(BaseModel):
    query: str
    db_name: str
    table_name: str
    request_id: str = "api-001"


class QueryResponse(BaseModel):
    request_id: str
    answer: str
    sql_executed: str | None = None
    raw_result: object = None
    metadata: dict = {}


@app.post("/query", response_model=QueryResponse)
def query_endpoint(req: QueryRequest):
    request = BotRequest(
        query=req.query,
        db_name=req.db_name,
        table_name=req.table_name,
        request_id=req.request_id,
    )
    response = bot.run(request)
    if response is None:
        raise HTTPException(status_code=503, detail="LLM call failed")
    return QueryResponse(
        request_id=response.request_id,
        answer=response.answer,
        sql_executed=response.sql_executed,
        raw_result=response.raw_result,
        metadata=response.metadata,
    )


@app.get("/health")
def health():
    return {"status": "ok"}
