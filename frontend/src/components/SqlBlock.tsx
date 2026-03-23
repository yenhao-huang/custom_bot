import { useState } from 'react'
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter'
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism'

interface Props {
  sql: string
}

export default function SqlBlock({ sql }: Props) {
  const [copied, setCopied] = useState(false)

  function handleCopy() {
    navigator.clipboard.writeText(sql).then(() => {
      setCopied(true)
      setTimeout(() => setCopied(false), 1500)
    })
  }

  return (
    <details className="collapsible-block">
      <summary>SQL Query</summary>
      <div className="sql-content">
        <button className="copy-btn" onClick={handleCopy}>
          {copied ? 'Copied!' : 'Copy'}
        </button>
        <SyntaxHighlighter language="sql" style={vscDarkPlus} customStyle={{ margin: 0, borderRadius: '6px' }}>
          {sql}
        </SyntaxHighlighter>
      </div>
    </details>
  )
}
