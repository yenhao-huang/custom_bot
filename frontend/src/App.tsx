import { useState } from 'react'
import { postQuery } from './api/client'
import type { QueryRequest, QueryResponse } from './api/client'
import QueryForm from './components/QueryForm'
import AnswerCard from './components/AnswerCard'
import SqlBlock from './components/SqlBlock'
import ResultTable from './components/ResultTable'
import './App.css'

export default function App() {
  const [loading, setLoading] = useState(false)
  const [response, setResponse] = useState<QueryResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(params: QueryRequest) {
    setLoading(true)
    setError(null)
    setResponse(null)
    try {
      const res = await postQuery(params)
      setResponse(res)
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        (err instanceof Error ? err.message : 'Unknown error')
      setError(msg)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app">
      <header>
        <h1>SQL Executer Bot</h1>
        <p className="subtitle">Ask questions about your database in natural language</p>
      </header>

      <main>
        <QueryForm onSubmit={handleSubmit} loading={loading} />

        {loading && (
          <div className="loading-state">
            <span className="spinner large" />
            <p>Generating SQL and querying database…</p>
          </div>
        )}

        {(response || error) && !loading && (
          <section className="results">
            <AnswerCard answer={response?.answer ?? ''} error={error} />
            {response?.sql_executed && <SqlBlock sql={response.sql_executed} />}
            {response?.raw_result && <ResultTable result={response.raw_result} />}
          </section>
        )}
      </main>
    </div>
  )
}
