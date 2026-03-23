# SQL Executer Bot

A natural language to SQL bot. The user asks a question in plain language; the LLM generates SQL via tool calling, executes it against the database, and returns a natural language answer.

## Architecture

```
UI  ──query──►  LLM (vllm / llama-server)  ──tool_call──►  Tool Executer (execute_sql)
    ◄─answer─                               ◄─sql result─
```

1. User sends a natural language query with database context (db\_name, table\_name)
2. LLM receives the query along with the `execute_sql` tool definition
3. LLM generates a `tool_calls` response containing a SQL query
4. Tool Executer runs the SQL against the actual database
5. SQL result is fed back to the LLM
6. LLM returns a final natural language answer

## Project Structure

```
custom_bot/
├── lib/
│   ├── schemas/
│   │   └── bot_schema.py          # BotRequest, ToolCall, ToolResult, BotResponse
│   ├── llm/
│   │   ├── tool_definitions.py    # execute_sql tool JSON schema
│   │   └── model_interface.py     # LLM HTTP client (vllm / llama-server)
│   ├── tools/
│   │   └── sql_executor.py        # SQLite / PostgreSQL executor
│   └── bot/
│       ├── prompt_manager.py      # YAML prompt loader
│       └── sql_bot.py             # 2-round agentic loop orchestrator
├── configs/
│   ├── bot_config.yml             # LLM, database, and prompt config
│   └── prompts/
│       └── sql_bot.yml            # System / user prompt templates
├── core/
│   └── run_bot.py                 # CLI entrypoint
├── api/
│   └── app.py                     # FastAPI web server
├── frontend/                      # React frontend (Vite + TypeScript)
│   ├── src/
│   │   ├── api/
│   │   │   └── client.ts          # axios wrapper, QueryRequest / QueryResponse types
│   │   ├── components/
│   │   │   ├── QueryForm.tsx      # db_name / table_name / query input form
│   │   │   ├── AnswerCard.tsx     # natural language answer display
│   │   │   ├── SqlBlock.tsx       # collapsible SQL block with syntax highlight
│   │   │   └── ResultTable.tsx    # collapsible raw result table
│   │   ├── App.tsx
│   │   └── App.css
│   ├── vite.config.ts             # dev proxy: /query → backend
│   └── package.json
└── requirements.txt
```

框架
* 前端: Vite + React + TypeScript
* 後端:
  * bot: vllm、llama-server
  * executer: psycopg2、sqlite3


## Setup

### Backend

```bash
pip install -r requirements.txt
```

### Frontend

```bash
cd frontend
npm install
```

## How to Use
```bash
# 開啟後端
uvicorn api.app:app --host <host1> --port <port1>

# 開啟前端
cd frontend
npm run dev -- --host <host2> --port <port2>

# 確保 vLLM 開啟
curl -v http://<vllm-host:vllm-port>/health
```

## Configuration

Edit [`configs/bot_config.yml`](configs/bot_config.yml):

```yaml
llm:
  platform: vllm          # "vllm" or "llama_server"
  model: /workspace/llm_model
  url: http://localhost:3132/v1/chat/completions
  max_tokens: 1024
  temperature: 0.1
  timeout: 60

database:
  db_type: sqlite          # "sqlite" or "postgresql"
  path: /tmp/example.db

  # For PostgreSQL:
  # db_type: postgresql
  # host: localhost
  # port: 5432
  # database: nas_db
  # user: myuser
  # password: mypassword

prompts:
  config_path: configs/prompts/sql_bot.yml
```

## Usage

### Frontend Dev Server

```bash
cd frontend
npm run dev
```

Opens at `http://localhost:5173`. The dev server proxies `/query` and `/health` to the backend automatically (configured in `vite.config.ts`).

To build for production:

```bash
npm run build   # output in frontend/dist/
```

### Backend: FastAPI Server

```bash
uvicorn api.app:app --host 0.0.0.0 --port 8080
```

**POST /query**

```json
{
  "query": "在資料庫中 layout element 欄位有幾個是空的?",
  "db_name": "nas_db",
  "table_name": "layout_table"
}
```

Response:

```json
{
  "request_id": "api-001",
  "answer": "在 layout_table 中，layout_element 欄位共有 42 個空值。",
  "sql_executed": "SELECT COUNT(*) FROM layout_table WHERE layout_element IS NULL",
  "raw_result": {"rows": [[42]], "columns": ["count"], "row_count": 1},
  "metadata": {"model": "...", "platform": "vllm", "total_tokens": 312}
}
```

**GET /health** — returns `{"status": "ok"}`

### CLI

```bash
cd /tmp2/howard/custom_bot

python core/run_bot.py \
  --query "在資料庫中 layout element 欄位有幾個是空的?" \
  --db_name nas_db \
  --table_name layout_table
```

Optional flags:
- `--config`      Path to config yaml (default: `configs/bot_config.yml`)
- `--request_id`  Custom request ID for tracing


## Notes

- Only `SELECT`, `WITH`, and `EXPLAIN` statements are permitted; write queries are blocked.
- SQL results are capped at 100 rows before being sent back to the LLM to avoid context overflow.
- Both vllm and llama-server use the same OpenAI-compatible `/v1/chat/completions` endpoint.
- For reliable tool calling, use models such as `Qwen2.5-72B-Instruct` or `Llama-3.1-8B-Instruct`.

## Issues
### executer output error (e.g., datetime)
TypeError: Object of type datetime is not JSON serializable