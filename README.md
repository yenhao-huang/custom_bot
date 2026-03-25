# Custom Bot

A multi-mode natural language bot. The user asks a question in plain language; the LLM selects the appropriate tool via tool calling, executes it, and returns a natural language answer.

Supported modes:
- **sql** — natural language → SQL → database query → answer
- **arxiv** — natural language → arXiv search (CC-BY-4.0 only) → PDF download → answer
- **all** — LLM chooses between both tools automatically

## Architecture

```
User query
    │
    ▼
CustomBot._build_messages()   (prompt selected by mode)
    │
    ▼
LLM Round 1  ──tool_call──►  Tool Executor
                                ├─ execute_sql     → SQLite / PostgreSQL
                                └─ fetch_cc4_data  → arXiv API + PDF download
    │
    ◄─── tool result ──────────────────────────────
    │
    ▼
LLM Round 2  ──► final natural language answer
```

## TODO
前端支援各種 tool

## Project Structure

```
custom_bot/
├── lib/
│   ├── schemas/
│   │   └── bot_schema.py           # BotRequest, ToolCall, ToolResult, BotResponse
│   ├── llm/
│   │   ├── tool_definitions.py     # execute_sql / fetch_cc4_data tool JSON schemas
│   │   └── model_interface.py      # LLM HTTP client (vllm / llama-server)
│   ├── tools/
│   │   ├── sql_executor.py         # SQLite / PostgreSQL executor
│   │   └── arxiv_collector.py      # arXiv CC-BY-4.0 fetcher + PDF downloader
│   └── bot/
│       ├── prompt_manager.py       # YAML prompt loader
│       └── custom_bot.py           # 2-round agentic loop orchestrator (sql / arxiv / all)
├── configs/
│   ├── bot_config.yml              # LLM, database, and per-mode prompt config
│   ├── tools_config.yml            # Per-tool settings (arxiv download_dir, max_results)
│   └── prompts/
│       ├── sql_bot.yml             # System / user prompt for sql mode
│       ├── arxiv_bot.yml           # System / user prompt for arxiv mode
│       └── all_bot.yml             # System / user prompt for all mode
├── core/
│   └── run_bot.py                  # CLI entrypoint
├── api/
│   └── app.py                      # FastAPI web server
├── frontend/                       # React frontend (Vite + TypeScript)
│   ├── src/
│   │   ├── api/
│   │   │   └── client.ts           # axios wrapper, QueryRequest / QueryResponse types
│   │   ├── components/
│   │   │   ├── QueryForm.tsx       # db_name / table_name / query input form
│   │   │   ├── AnswerCard.tsx      # natural language answer display
│   │   │   ├── SqlBlock.tsx        # collapsible SQL block with syntax highlight
│   │   │   └── ResultTable.tsx     # collapsible raw result table
│   │   ├── App.tsx
│   │   └── App.css
│   ├── vite.config.ts              # dev proxy: /query → backend
│   └── package.json
└── requirements.txt
```

框架
* 前端: Vite + React + TypeScript
* 後端:
  * bot: vllm、llama-server
  * sql executor: psycopg2、sqlite3
  * arxiv: urllib + xml.etree (stdlib only)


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

### `configs/bot_config.yml`

```yaml
llm:
  platform: vllm          # "vllm" or "llama_server"
  model: /workspace/llm_model
  url: http://localhost:3132/v1/chat/completions
  max_tokens: 1024
  temperature: 0.1
  timeout: 60

database:
  db_type: postgresql      # "sqlite" or "postgresql"
  host: localhost
  port: 5432
  database: nas_db
  user: myuser
  password: mypassword

  # SQLite alternative:
  # db_type: sqlite
  # path: /tmp/example.db

prompts:
  sql:   configs/prompts/sql_bot.yml
  arxiv: configs/prompts/arxiv_bot.yml
  all:   configs/prompts/all_bot.yml
```

### `configs/tools_config.yml`

```yaml
arxiv:
  download_dir: /tmp2/howard/custom_bot/results/arxiv_download
  max_results: 20
```

## Usage

### CLI

```bash
cd /tmp2/howard/custom_bot

# SQL mode
python core/run_bot.py \
  --mode sql \
  --query "表中有幾筆資料" \
  --db_name nas_db \
  --table_name layout_table \
  --schema_name public

# arXiv mode
python core/run_bot.py \
  --mode arxiv \
  --query "find recent papers on retrieval augmented generation"

# All tools (LLM decides)
python core/run_bot.py \
  --mode all \
  --query "..." \
  --db_name nas_db \
  --table_name layout_table
```

CLI flags:
| Flag | Default | Description |
|---|---|---|
| `--mode` | `all` | `sql` / `arxiv` / `all` |
| `--config` | `configs/bot_config.yml` | Bot config path |
| `--tools_config` | `configs/tools_config.yml` | Tools config path |
| `--db_name` | `""` | Database name (sql / all mode) |
| `--table_name` | `""` | Table name (sql / all mode) |
| `--schema_name` | `public` | Table schema name (sql / all mode) |
| `--request_id` | auto | Custom request ID for tracing |

### Backend: FastAPI Server

```bash
uvicorn api.app:app --host 0.0.0.0 --port 8080
```

**POST /query**

```json
{
  "query": "layout element 欄位有幾個是空的?",
  "db_name": "nas_db",
  "table_name": "layout_table",
  "schema_name": "public"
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

## Notes

- Only `SELECT`, `WITH`, and `EXPLAIN` statements are permitted for SQL; write queries are blocked.
- SQL results are capped at 100 rows before being sent back to the LLM to avoid context overflow.
- arXiv fetcher filters only CC-BY-4.0 licensed papers (`creativecommons.org/licenses/by/4.0`).
- Downloaded PDFs are saved as `{arxiv_id}.pdf` under `download_dir`; existing files are skipped.
- Both vllm and llama-server use the same OpenAI-compatible `/v1/chat/completions` endpoint.
- For reliable tool calling, use models such as `Qwen2.5-72B-Instruct` or `Llama-3.1-8B-Instruct`.

## Issues
### executer output error (e.g., datetime)
TypeError: Object of type datetime is not JSON serializable
