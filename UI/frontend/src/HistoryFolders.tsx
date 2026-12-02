import { useEffect, useState } from 'react'
import { api,errorText,jsonRequest } from './assessments'

type Folder={id:string;name:string;course:string;papers:number;created_at:string}
export default function HistoryFolders({course,trash,back}:{course:string;trash:boolean;back:()=>void}){
  const [rows,setRows]=useState<Folder[]>(),[selected,setSelected]=useState<string[]>([])
  const [error,setError]=useState(''),[busy,setBusy]=useState(false)
  useEffect(()=>{
    const c=new AbortController()
    api<Folder[]>('history/folders?trashed='+trash+'&course='+encodeURIComponent(trash?'':course),{signal:c.signal})
      .then(setRows).catch(e=>{if(!c.signal.aborted)setError(errorText(e))})
    return ()=>c.abort()
  },[course,trash])
  async function apply(){
    if(!selected.length||busy)return
    if(!trash&&!window.confirm('Move '+selected.length+' selected batches to Trash? You can restore them from History.'))return
    setBusy(true);setError('')
    try{await api('history/trash',jsonRequest('POST',{ids:selected,trashed:!trash}))
      setRows(old=>old?.filter(r=>!selected.includes(r.id)));setSelected([])
    }catch(e){setError(errorText(e))}finally{setBusy(false)}
  }
  return <section className="studio-panel"><header><h2>{trash?'Trash':course+' · Manage batches'}</h2><button disabled={busy} onClick={back}>Back to history</button></header>
    {error&&<p role="alert">{error}</p>}
    {rows===undefined?<p>Loading batches…</p>:!rows.length?<p>{trash?'Trash is empty.':'No active batches in this course.'}</p>:<>
      <div className="import-actions"><label><input type="checkbox" disabled={busy} checked={selected.length===rows.length} onChange={e=>setSelected(e.target.checked?rows.map(r=>r.id):[])}/> Select all batches</label>
      <button disabled={!selected.length||busy} onClick={apply}>{trash?'Restore':'Move to Trash'} ({selected.length})</button></div>
      <div className="batch-table"><table><thead><tr><th>Select</th><th>Course</th><th>Batch</th><th>Sheets</th><th>Created (UTC)</th></tr></thead>
      <tbody>{rows.map(r=><tr key={r.id}><td><input type="checkbox" aria-label={'Select '+r.name} disabled={busy} checked={selected.includes(r.id)} onChange={e=>setSelected(old=>e.target.checked?[...old,r.id]:old.filter(id=>id!==r.id))}/></td>
      <td>{r.course}</td><td>{r.name}</td><td>{r.papers}</td><td>{r.created_at}</td></tr>)}</tbody></table></div>
    </>}
  </section>
}
