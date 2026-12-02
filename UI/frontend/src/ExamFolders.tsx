import { examTitle, type Assessment } from './assessments'

export default function ExamChooser({exam,catalog,select}:{exam:Assessment;catalog:Assessment[];select:(id:string)=>void}){
  const names=[...new Set(catalog.map(e=>e.course))]
  const exams=catalog.filter(e=>e.course===exam.course)
  return <div className="exam-chooser field-row"><label>Course<select aria-label="Course" value={exam.course} onChange={e=>select(catalog.find(x=>x.course===e.target.value)!.id)}>
    {names.map(n=><option key={n}>{n}</option>)}</select></label>
    {(exams.length>1 || examTitle(exam)) && <label>Exam<select aria-label="Exam" value={exam.id} onChange={e=>select(e.target.value)}>
      {exams.map(e=><option key={e.id} value={e.id}>{examTitle(e)||e.course}</option>)}</select></label>}
    <span>Form{exam.size} · {Object.keys(exam.keys).length} answer key{Object.keys(exam.keys).length===1?'':'s'} · Current scale: {exam.max_score}</span>
  </div>
}
