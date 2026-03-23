import { useState } from 'react'
import type { FormEvent } from 'react'
import type { QueryRequest } from '../api/client'

interface Props {
  onSubmit: (params: QueryRequest) => void
  loading: boolean
}

export default function QueryForm({ onSubmit, loading }: Props) {
  const [dbName, setDbName] = useState('')
  const [tableName, setTableName] = useState('')
  const [query, setQuery] = useState('')

  function handleSubmit(e: FormEvent) {
    e.preventDefault()
    if (!dbName.trim() || !tableName.trim() || !query.trim()) return
    onSubmit({ db_name: dbName.trim(), table_name: tableName.trim(), query: query.trim() })
  }

  return (
    <form className="query-form" onSubmit={handleSubmit}>
      <div className="form-row">
        <div className="form-field">
          <label htmlFor="db_name">Database name</label>
          <input
            id="db_name"
            type="text"
            placeholder="e.g. nas_db"
            value={dbName}
            onChange={e => setDbName(e.target.value)}
            required
          />
        </div>
        <div className="form-field">
          <label htmlFor="table_name">Table name</label>
          <input
            id="table_name"
            type="text"
            placeholder="e.g. layout_table"
            value={tableName}
            onChange={e => setTableName(e.target.value)}
            required
          />
        </div>
      </div>
      <div className="form-field">
        <label htmlFor="query">Query</label>
        <textarea
          id="query"
          rows={3}
          placeholder="e.g. layout element 欄位有幾個是空的？"
          value={query}
          onChange={e => setQuery(e.target.value)}
          required
        />
      </div>
      <button type="submit" disabled={loading}>
        {loading ? <span className="spinner" /> : 'Submit'}
      </button>
    </form>
  )
}
