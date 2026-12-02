import { Camera, FileImage, FolderClock, ScanLine, Upload } from 'lucide-react'
import { NO_EXAM_CODE } from './examCode'
import GradedSheetPreview from './GradedSheetPreview'
import { type SheetPreview } from './sheetPreview'
import type { ReactNode } from 'react'

type Props = {
  name: string; image: string; marked?: SheetPreview; hasSheet: boolean
  file: File | null; size: number; code: string; keyCode: string; codes: string[]
  samples: {id:string}[]; selectedSample: string; busy: boolean; saved: boolean
  aligned: boolean; message: string; controls: ReactNode
  chooseCode: (code:string)=>void; chooseKey: (code:string)=>void; chooseSample: (id:string)=>void
  setAligned: (value:boolean)=>void; upload: ()=>void; capture: ()=>void; grade: ()=>void; history: ()=>void
}

export default function ScanSheetWorkspace(p: Props) {
  return <section className="single-scan" aria-label="Single-sheet scanner">
    <div className="scan-document">
      <header><ScanLine size={19}/><h2>{p.marked ? 'Graded sheet' : 'Sheet preview'}</h2>
        {p.hasSheet && <small title={p.name}>{p.name}</small>}</header>
      {p.marked ? <GradedSheetPreview sheet={p.marked} name={p.name}/> :
        p.hasSheet ? <img className="scan-original" src={p.image || undefined} alt={'Answer sheet '+p.name}/> :
        <button className="scan-empty" onClick={p.upload}><FileImage size={40}/><strong>Choose an answer sheet</strong><small>JPG or PNG · up to 10 MB</small></button>}
    </div>
    <div className="scan-controls studio-panel">
      <h2>Scan one sheet</h2>
      <div className="import-actions"><button disabled={p.busy} onClick={p.upload}><Upload/>Upload image</button>
        <button disabled={p.busy} onClick={p.capture}><Camera/>Camera</button></div>
      <label>Exam code<select value={p.code} disabled={p.busy} onChange={e=>p.chooseCode(e.target.value)}>
        {[...new Set([...p.codes,NO_EXAM_CODE])].map(c=><option key={c}>{c}</option>)}</select></label>
      {p.code===NO_EXAM_CODE && !p.codes.includes(NO_EXAM_CODE) && <label>Answer key for uncoded sheet<select value={p.keyCode} disabled={p.busy} onChange={e=>p.chooseKey(e.target.value)}>{p.codes.map(c=><option key={c}>{c}</option>)}</select></label>}
      {p.samples.length>0 && <label>Practice sheet<select value={p.selectedSample} disabled={p.busy} onChange={e=>p.chooseSample(e.target.value)}>
        <option value="" disabled>Choose a sample…</option>{p.samples.map(s=><option key={s.id}>{s.id}</option>)}</select></label>}
      {p.file && <label className="checkline"><input type="checkbox" checked={p.aligned} disabled={p.busy||p.saved} onChange={e=>p.setAligned(e.target.checked)}/>Image already aligned to 1200 × 1700 px</label>}
      <div className="scan-submit">
        {p.marked?.summary && <strong>{p.marked.summary}</strong>}
        {p.file && !p.saved && <small>Check that all four corners are visible and the sheet matches Form{p.size}.</small>}
        <button className="action-primary" disabled={p.busy||!p.hasSheet||p.saved} onClick={p.grade}><ScanLine size={16}/>{p.busy?'Grading…':p.saved?'Sheet saved':'Grade & save'}</button>
        {p.saved && <button onClick={p.history}><FolderClock size={16}/> View saved submission</button>}
        {p.message && <small role="status">{p.message}</small>}
      </div>
    </div>
    {p.controls}
  </section>
}
