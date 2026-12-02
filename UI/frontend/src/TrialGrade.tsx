import { useEffect, useRef, useState } from 'react'
import type { Exam } from './ExamPage'
import { readPreview, type SheetPreview } from './GradedSheetPreview'

type Grade = {
  correct: number
  total_questions: number
  final_score: number
  items: { question: number; answer: string | null; correct_answer: string; status: string; points: number }[]
}

const statuses: Record<string, string> = {
  VALID: 'Single mark', BLANK: 'Blank', MULTIPLE: 'Multiple marks', UNCERTAIN: 'Uncertain',
}

export default function TrialGrade({ image, exam, onPreview }: { image: File; exam: Exam; onPreview: (sheet?: SheetPreview) => void }) {
  const [confirmed, setConfirmed] = useState(false)
  const [pending, setPending] = useState(false)
  const [grade, setGrade] = useState<Grade | null>(null)
  const [error, setError] = useState('')
  const [trialId, setTrialId] = useState('')
  const [saved, setSaved] = useState(false)
  const [onlyMissed, setOnlyMissed] = useState(false)
  const active = useRef<AbortController | null>(null)
  useEffect(() => () => active.current?.abort(), [])

  async function submit(save = false) {
    if (!confirmed || active.current) return
    const controller = new AbortController()
    active.current = controller
    setPending(true)
    setError('')
    if (!save) { setGrade(null); onPreview(); setSaved(false); setTrialId(''); setOnlyMissed(false) }
    const body = new FormData()
    body.append('file', image)
    body.append('exam_code', exam.code)
    body.append('answers', JSON.stringify(exam.answers))
    body.append('confirmed_form20', 'true')
    if (save) body.append('save_token', trialId)
    else body.append('include_preview', 'true')
    try {
      const res = await fetch('/api/sheets/grade', { method: 'POST', body, signal: controller.signal })
      const data = await res.json().catch(() => null)
      if (!res.ok || !data?.grade || data.exam_code !== exam.code) {
        throw new Error(typeof data?.detail === 'string' ? data.detail : 'No grading result received.')
      }
      if (!controller.signal.aborted) {
        setGrade(data.grade)
        if (save) setSaved(Boolean(data.submission_id))
        else { setTrialId(data.trial_id ?? ''); onPreview(readPreview(data)) }
      }
    } catch (cause) {
      if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : 'Could not grade the sheet.')
    } finally {
      active.current = null
      if (!controller.signal.aborted) setPending(false)
    }
  }

  return <section className="trial-grade">
    <label><input type="checkbox" checked={confirmed} disabled={pending}
      onChange={event => { setConfirmed(event.target.checked); setGrade(null); onPreview(); setError('') }} />
      I confirm this 20-question sheet is upright, shows all four corners and matches exam code {exam.code}.
    </label>
    <button type="button" className="primary-button" disabled={!confirmed || pending} onClick={() => submit()}>
      {pending ? 'Grading…' : 'Grade sheet'}
    </button>
    {error && <p role="alert">{error}</p>}
    {grade && <>
      <div className="result-card" role="status">
        <div><h3>Results for exam code {exam.code}</h3><p>{grade.correct}/{grade.total_questions} correct</p></div>
        <strong aria-label={`Score ${grade.final_score} out of 10`}>{grade.final_score}<small>/10</small></strong>
      </div>
      <button type="button" className="secondary-button" disabled={!trialId || saved || pending}
        onClick={() => submit(true)}>Save submission</button>
      {saved && <p role="status">Submission saved. Open History to view it.</p>}
      <div className="question-filter" role="group" aria-label="Filter results">
        <button aria-pressed={!onlyMissed} onClick={() => setOnlyMissed(false)}>All ({grade.total_questions})</button>
        <button aria-pressed={onlyMissed} onClick={() => setOnlyMissed(true)}>Incorrect ({grade.total_questions - grade.correct})</button>
      </div>
      {onlyMissed && grade.correct === grade.total_questions ? <p>All answers are correct.</p> :
      <table><thead><tr>{['Question', 'Detected answer', 'Answer key', 'Status', 'Score'].map(h => <th key={h}>{h}</th>)}</tr></thead>
        <tbody>{grade.items.filter(row => !onlyMissed || row.points === 0).map(row => <tr key={row.question} data-status={row.status}>
          <td>{row.question}</td><td>{row.answer ?? '—'}</td><td>{row.correct_answer}</td>
          <td>{statuses[row.status]}</td><td>{row.points}</td>
        </tr>)}</tbody>
      </table>}
    </>}
  </section>
}
