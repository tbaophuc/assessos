import { useEffect, useRef, useState } from 'react'
import type { Exam } from './ExamPage'
import TrialGrade from './TrialGrade'
import GradedSheetPreview from './GradedSheetPreview'
import { type SheetPreview } from './sheetPreview'

type Props = {
  exam: Exam | null
  image: File | null
  onImageChange: (file: File | null) => void
  onOpenExam: () => void
}

export default function GradingPage({
  exam,
  image,
  onImageChange,
  onOpenExam,
}: Props) {
  const preview = useRef<HTMLImageElement>(null)
  const [marked, setMarked] = useState<{ image: File; exam: Exam; sheet: SheetPreview } | null>(null)
  const showMarked = marked && marked.image === image && marked.exam === exam
  const [inspection, setInspection] = useState<{
    file: File
    message: string
    failed: boolean
  } | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!image || !preview.current) return

    const url = URL.createObjectURL(image)
    preview.current.src = url
    const controller = new AbortController()
    const body = new FormData()
    body.append('file', image)

    async function inspect(file: File) {
      try {
        const response = await fetch('/api/sheets/inspect', {
          method: 'POST', body, signal: controller.signal,
        })
        const data = await response.json().catch(() => null)
        if (!response.ok) {
          throw new Error(typeof data?.detail === 'string' ? data.detail :
            'Image inspection failed. Try again.')
        }
        if (typeof data?.filename !== 'string' || !['JPEG', 'PNG'].includes(data.format)
          || !Number.isInteger(data.width) || !Number.isInteger(data.height)
          || data.width <= 0 || data.height <= 0) {
          throw new Error('Invalid image inspection response.')
        }
        if (!controller.signal.aborted) setInspection({ file, failed: false,
          message: `Image verified: ${data.filename} · ${data.format} · ${data.width} × ${data.height} px.` })
      } catch (cause) {
        if (!controller.signal.aborted) setInspection({ file, failed: true,
          message: cause instanceof TypeError ? 'Cannot reach the server. Select the image again to retry.'
            : cause instanceof Error ? cause.message : 'Could not inspect the image.' })
      }
    }
    void inspect(image)
    return () => {
      controller.abort()
      URL.revokeObjectURL(url)
    }
  }, [image])

  if (!exam) {
    return (
      <section className="empty-state">
        <h2>Set up an exam first</h2>
        <p>
          Save the exam details and all 20 answers
          before uploading a sheet.
        </p>
        <button
          type="button"
          className="primary-button"
          onClick={onOpenExam}
        >
          Set up exam
        </button>
      </section>
    )
  }

  return (
    <section className="exam-panel">
      <h2>Upload an answer sheet</h2>

      <div className="saved-exam">
        <strong>{exam.subject} · {exam.title}</strong>
        <p>Exam code: {exam.code} · 20 questions</p>
      </div>

      <p className="development-note">
        Choose a clear JPG or PNG with all four corners visible.
        Maximum file size is 10 MB.
      </p>

      <label>
        Choose sheet image
        <input
          type="file"
          accept="image/jpeg,image/png"
          onChange={(event) => {
            const file = event.target.files?.[0]

            // Allow the same file to be selected again after removal.
            event.target.value = ''

            if (!file) return

            setError('')
            setInspection(null)

            if (!['image/jpeg', 'image/png'].includes(file.type)) {
              onImageChange(null)
              setError('Select a JPG or PNG image.')
              return
            }

            if (file.size > 10 * 1024 * 1024) {
              onImageChange(null)
              setError('Image exceeds 10 MB. Choose a smaller file.')
              return
            }

            onImageChange(file)
          }}
        />
      </label>

      {error && (
        <p role="alert" style={{ color: '#b42318' }}>
          {error}
        </p>
      )}

      {image ? (
        <div className="grading-workspace">
          <figure className="grading-sheet">
            <figcaption>{showMarked ? 'Graded sheet' : 'Current sheet'} <strong>{image.name}</strong></figcaption>
            <div style={showMarked ? {display:'none'} : undefined} className="grading-paper"><img ref={preview} alt="Selected answer sheet" /></div>
            {showMarked && <GradedSheetPreview sheet={marked.sheet} name={image.name}/>}

          <button
            type="button"
            className="secondary-button"
            onClick={() => {
              onImageChange(null)
              setError('')
            }}
          >
            Remove or replace image
          </button>
          </figure>
          <div className="grading-controls">
          <p className="development-note" role={inspection?.file === image && inspection.failed ? 'alert' : 'status'}>
            {inspection?.file === image ? inspection.message : 'Checking image…'}
          </p>
          {inspection?.file === image && !inspection.failed && <TrialGrade image={image} exam={exam}
            onPreview={sheet=>setMarked(sheet ? {image,exam,sheet} : null)} />}
          </div>
        </div>
      ) : (
        <p className="development-note">
          No answer sheet selected.
        </p>
      )}
    </section>
  )
}
