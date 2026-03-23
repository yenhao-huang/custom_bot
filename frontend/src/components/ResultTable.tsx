import type { RawResult } from '../api/client'

interface Props {
  result: RawResult
}

export default function ResultTable({ result }: Props) {
  return (
    <details className="collapsible-block">
      <summary>Raw Result</summary>
      <div className="table-content">
        {result.error ? (
          <p className="table-error">{result.error}</p>
        ) : (
          <table>
            <thead>
              <tr>
                {(result.columns ?? []).map(col => (
                  <th key={col}>{col}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {(result.rows ?? []).map((row, i) => (
                <tr key={i}>
                  {row.map((cell, j) => (
                    <td key={j}>{String(cell ?? '')}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <p className="row-count">
          {result.row_count !== undefined ? `${result.row_count} row(s)` : ''}
        </p>
      </div>
    </details>
  )
}
