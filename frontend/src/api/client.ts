import axios from 'axios'

export interface QueryRequest {
  query: string
  db_name: string
  table_name: string
  request_id?: string
}

export interface RawResult {
  rows?: unknown[][]
  columns?: string[]
  row_count?: number
  error?: string
}

export interface QueryResponse {
  request_id: string
  answer: string
  sql_executed: string | null
  raw_result: RawResult | null
  metadata: Record<string, unknown>
}

export async function postQuery(params: QueryRequest): Promise<QueryResponse> {
  const res = await axios.post<QueryResponse>('/query', params)
  return res.data
}
