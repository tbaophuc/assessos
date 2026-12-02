import { useRef, useState, type ReactNode } from 'react'
import { Maximize2, X } from 'lucide-react'
import './GradedSheetPreview.css'

type Mark = { question: number; status: string }
export type SheetPreview = { src: string; flags: string; summary?: string }

export function readPreview(data: { annotated_sheet?: string; grade: { items: Mark[]; final_score: number; max_score?: number; correct: number } }): SheetPreview | undefined {
  if (!data.annotated_sheet) return
  const flags = data.grade.items
    .filter(item => item.status !== 'VALID')
    .map(item => 'Q' + item.question + ' ' + item.status.toLowerCase())
  return { src: data.annotated_sheet, flags: flags.join(' · '),
    summary: `Score: ${data.grade.final_score}/${data.grade.max_score ?? 10} · ${data.grade.correct}/${data.grade.items.length} correct` }
}

type Props = { sheet: SheetPreview; name: string; onOpen?: () => void; children?: ReactNode }

export default function GradedSheetPreview({ sheet, name, onOpen, children }: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [zoomed,setZoomed] = useState(false)
  const label = 'Sheet review: ' + name
  return <div className="marked-sheet">
    <button type="button" className="marked-thumbnail" aria-label={label} aria-haspopup="dialog"
      onClick={() => { setZoomed(false); dialog.current?.showModal(); onOpen?.() }}>
      <img src={sheet.src} alt={label} />
      <span aria-hidden="true"><Maximize2 size={15}/></span>
    </button>
    {sheet.flags && <small className="marked-flags" title={sheet.flags}>{sheet.flags}</small>}
    <dialog className="marked-dialog" aria-label={label} ref={dialog}>
      <header><div><strong>{label}</strong>{sheet.summary && <p className="review-score">{sheet.summary}</p>}</div>
        <div className="review-actions"><button type="button" aria-pressed={zoomed} onClick={()=>setZoomed(!zoomed)}>{zoomed?'Fit sheet':'Zoom in'}</button>
        <button type="button" onClick={() => dialog.current?.close()} aria-label="Close sheet review"><X size={18}/></button></div></header>
      {children}
      {sheet.flags && <p>{sheet.flags}</p>}
      <div className={'marked-scroll'+(zoomed?' is-zoomed':'')}><img src={sheet.src || undefined} alt={label}/></div>
    </dialog>
  </div>
}
