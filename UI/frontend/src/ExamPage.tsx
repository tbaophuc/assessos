import './ExamPage.css'
import { NO_EXAM_CODE } from './examCode'

export type Exam = {
  subject: string
  title: string
  code: string
  answers: string[]
}

type Props = {
  draft: Exam
  saved: Exam | null
  onChange: (exam: Exam) => void
  onSave: (exam: Exam) => void
}

const choices = ['A', 'B', 'C', 'D']

export default function ExamPage({
  draft,
  saved,
  onChange,
  onSave,
}: Props) {
  const completed = draft.answers.filter(Boolean).length

  function updateAnswer(index: number, value: string) {
    const answers = [...draft.answers]
    answers[index] = value
    onChange({ ...draft, answers })
  }

  function renderAnswerColumn(startIndex: number) {
    return (
      <div className="omr-answer-column">
        <h4>
          Question {startIndex + 1}–{startIndex + 10}
        </h4>

        <div className="omr-column-heading" aria-hidden="true">
          <span>Question</span>
          {choices.map((choice) => (
            <span key={choice}>{choice}</span>
          ))}
        </div>

        {Array.from({ length: 10 }, (_, offset) => {
          const index = startIndex + offset
          const answer = draft.answers[index]

          return (
            <div
              key={index}
              className={`omr-answer-row ${
                answer ? 'is-complete' : ''
              }`}
              role="group"
              aria-label={`Answer for question ${index + 1}`}
            >
              <span className="omr-question-number">
                {index + 1}
              </span>

              {choices.map((choice) => (
                <label className="omr-choice" key={choice}>
                  <input
                    type="radio"
                    name={`question-${index + 1}`}
                    value={choice}
                    checked={answer === choice}
                    required
                    aria-label={`Question ${index + 1}, option ${choice}`}
                    onChange={() => updateAnswer(index, choice)}
                  />
                  <span className="omr-bubble" aria-hidden="true">
                    {choice}
                  </span>
                </label>
              ))}
            </div>
          )
        })}
      </div>
    )
  }

  return (
    <section className="omr-exam-panel">
      <h2>Set up exam</h2>

      <p className="omr-description">
        Enter the exam details and select one correct answer per question.
      </p>

      <form
        onSubmit={(event) => {
          event.preventDefault()

          const exam: Exam = {
            subject: draft.subject.trim(),
            title: draft.title.trim(),
            code: draft.code.trim(),
            answers: [...draft.answers],
          }

          if (!exam.subject || !exam.title || !exam.code) {
            window.alert('Complete all exam details.')
            return
          }

          if (
            exam.answers.length !== 20 ||
            exam.answers.some((answer) => !choices.includes(answer))
          ) {
            window.alert('Select an answer for all 20 questions.')
            return
          }

          onSave(exam)
        }}
      >
        <div className="omr-exam-fields">
          <label>
            Course
            <input
              required
              value={draft.subject}
              placeholder="e.g. Mathematics"
              onChange={(event) =>
                onChange({ ...draft, subject: event.target.value })
              }
            />
          </label>

          <label>
            Exam title
            <input
              required
              value={draft.title}
              placeholder="e.g. Midterm exam"
              onChange={(event) =>
                onChange({ ...draft, title: event.target.value })
              }
            />
          </label>

          <div className="exam-code-field">
            <label>Exam code
              <input required disabled={draft.code===NO_EXAM_CODE} value={draft.code}
                placeholder="e.g. 101" onChange={e=>onChange({...draft,code:e.target.value})}/>
            </label>
            <label className="no-code-choice"><input type="checkbox" checked={draft.code===NO_EXAM_CODE}
              onChange={e=>onChange({...draft,code:e.target.checked ? NO_EXAM_CODE : ''})}/> No exam code</label>
          </div>
        </div>

        <div className="omr-answer-title">
          <div>
            <h3>Answer key</h3>
            <p>Select A, B, C or D for each question.</p>
          </div>

          <span className="omr-progress" aria-live="polite">
            {completed}/20 complete
          </span>
        </div>

        <div className="omr-answer-sheet">
          {renderAnswerColumn(0)}
          {renderAnswerColumn(10)}
        </div>

        <button className="primary-button" type="submit">
          Save exam
        </button>
      </form>

      {saved && (
        <div className="omr-saved-exam" role="status">
          <strong>Exam saved for this session</strong>

          <p>
            {saved.subject} · {saved.title} · Exam code {saved.code}
          </p>

          <details>
            <summary>View saved answer key</summary>
            <p>
              {saved.answers
                .map((answer, index) => `${index + 1}: ${answer}`)
                .join(' · ')}
            </p>
          </details>

          <small>
            After editing, select Save exam to update the key.
            These details are stored for this session only.
          </small>
        </div>
      )}
    </section>
  )
}