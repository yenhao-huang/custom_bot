interface Props {
  answer: string
  error: string | null
}

export default function AnswerCard({ answer, error }: Props) {
  if (error) {
    return (
      <div className="card error-card">
        <h3>Error</h3>
        <p>{error}</p>
      </div>
    )
  }
  return (
    <div className="card answer-card">
      <h3>Answer</h3>
      <p>{answer}</p>
    </div>
  )
}
