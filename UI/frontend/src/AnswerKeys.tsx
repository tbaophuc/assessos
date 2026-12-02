import { useState } from 'react'
import { api,errorText,examTitle,jsonRequest,type Assessment } from './assessments'
import { NO_EXAM_CODE } from './examCode'

type Props={exam:Assessment; catalog:Assessment[]; onSaved:(exam:Assessment)=>void; openBatch:()=>void}
type KeyRow={code:string; answers:string[]}

export default function AnswerKeys({exam,catalog,onSaved,openBatch}:Props){
  const [creating,setCreating]=useState(false)
  const [course,setCourse]=useState(exam.course),[title,setTitle]=useState(examTitle(exam))
  const [size,setSize]=useState(exam.size)
  const [maxScore,setMaxScore]=useState(exam.max_score)
  const [rows,setRows]=useState<KeyRow[]>(Object.entries(exam.keys).map(([code,answers])=>({code,answers})))
  const [active,setActive]=useState(0),[busy,setBusy]=useState(false),[notice,setNotice]=useState('')
  const [pasted,setPasted]=useState('')
  const current=rows[active]
  function update(patch:Partial<KeyRow>){setRows(rows.map((r,i)=>i===active?{...r,...patch}:r))}
  function startNew(){
    setCreating(true);setCourse('');setTitle('');setSize(20);setMaxScore(10);setActive(0);setNotice('');setPasted('')
    setRows([{code:NO_EXAM_CODE,answers:Array(20).fill('')}])
  }
  async function save(){
    const savedTitle=!creating && !examTitle(exam) && !title.trim() ? exam.title : title.trim()
    const keys=Object.fromEntries(rows.map(r=>[r.code.trim(),r.answers]))
    if(!course.trim()||!savedTitle||rows.some(r=>!r.code.trim()||r.answers.some(a=>!a))||Object.keys(keys).length!==rows.length){
      setNotice('Enter a course and exam title, give each key a unique code, and answer every question.');return
    }
    setBusy(true)
    try{
      const saved=await api<Assessment>(creating?'exams':'exams/'+exam.id,jsonRequest(creating?'POST':'PUT',{course,title:savedTitle,size,max_score:maxScore,keys,revision:exam.revision}))
      setCreating(false);setNotice('Answer keys saved.');onSaved(saved)
    }catch(e){setNotice(errorText(e))}finally{setBusy(false)}
  }
  return <section className="studio-panel key-editor">
    <header><div><h2>{creating?'New course or exam':'Answer keys'}</h2><p>{creating?'Choose an existing course or enter a new course name.':'Set the correct choice for each question and exam code.'}</p></div>
    <button disabled={busy} onClick={startNew}>New course or exam</button></header>
    <fieldset disabled={busy}>
      <div className="field-row"><label>Course name<input list="course-names" value={course} onChange={e=>setCourse(e.target.value)}/></label>
      <datalist id="course-names">{[...new Set(catalog.map(x=>x.course))].map(n=><option key={n}>{n}</option>)}</datalist>
      <label>Exam title<input value={title} onChange={e=>setTitle(e.target.value)}/></label>
      <label>Sheet format<select value={size} disabled={!creating} onChange={e=>{const n=Number(e.target.value);setSize(n);setRows(rows.map(r=>({...r,answers:Array.from({length:n},(_,i)=>r.answers[i]??'')})))}}>
        <option value={20}>20 questions</option><option value={40}>40 questions</option></select></label>
      <label>Score scale<select value={maxScore} onChange={e=>setMaxScore(e.target.value==='100'?100:10)}>
        <option value={10}>10 points</option><option value={100}>100 points</option></select></label>
      <span>{maxScore/size} points per correct answer</span></div>
      <div className="key-tabs">{rows.map((r,i)=><button key={i} aria-pressed={i===active} onClick={()=>setActive(i)}>{r.code||'New code'}</button>)}
      <button onClick={()=>{setRows([...rows,{code:'',answers:Array(size).fill('')}]);setActive(rows.length)}}>+ Add exam code</button></div>
      <div className="field-row"><label>Exam code<input value={current.code===NO_EXAM_CODE?'':current.code} disabled={current.code===NO_EXAM_CODE} onChange={e=>update({code:e.target.value})}/></label>
      <label className="checkline"><input type="checkbox" checked={current.code===NO_EXAM_CODE} onChange={e=>update({code:e.target.checked?NO_EXAM_CODE:''})}/>No exam code</label>
      {rows.length>1&&<button onClick={()=>{setRows(rows.filter((_,i)=>i!==active));setActive(0)}}>Remove this key</button>}
      <span>{current.answers.filter(Boolean).length}/{size} answers</span></div>
      <details className="paste-key"><summary>Paste a complete answer key</summary>
        <label>Answers in question order<input placeholder="A B C D …" value={pasted} onChange={e=>setPasted(e.target.value)}/></label>
        <button onClick={()=>{
          const answers=pasted.toUpperCase().replace(/[\s,;]+/g,'').split('')
          if(answers.length!==size||answers.some(a=>!['A','B','C','D'].includes(a))){setNotice('Enter exactly '+size+' choices from A to D.');return}
          update({answers});setPasted('');setNotice('Key filled. Save answer keys to use it for grading.')
        }}>Apply to current key</button>
      </details>
      <div className="key-cells">{current.answers.map((a,i)=><label key={i}>Q{i+1}<select aria-label={'Answer '+(i+1)} value={a} onChange={e=>update({answers:current.answers.map((v,j)=>i===j?e.target.value:v)})}>
        <option value="">—</option>{['A','B','C','D'].map(v=><option key={v}>{v}</option>)}</select></label>)}</div>
    </fieldset>
    <footer><button className="action-primary" disabled={busy} onClick={save}>Save answer keys</button>{!creating&&<button onClick={openBatch}>Open batch grading</button>}<span role="status">{notice}</span></footer>
  </section>
}
