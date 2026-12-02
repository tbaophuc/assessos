import { useEffect,useState } from 'react'
import { House,ScanLine,Layers,Clock3,ChartColumn,Settings,Cpu,GraduationCap,FolderOpen } from 'lucide-react'
import { api,errorText,type Assessment,type BatchDetail } from './assessments'
import ExamChooser from './ExamFolders'
import ExamDashboard from './ExamDashboard'
import BatchGrading from './BatchGrading'
import BatchHistory from './BatchHistory'
import AnswerKeys from './AnswerKeys'
import CourseHistory from './CourseHistory'
import HistoryPage from './HistoryPage'
import GraphicWorkspace from './GraphicWorkspace'
import './App.css'
import './ExamDashboard.css'
import './Workspace.css'
import './Desktop.css'
import './AssessmentWorkspace.css'

const pages=['Dashboard','Scan sheets','Batch grading','Answer key','History','Reports','Settings'] as const
type Page=(typeof pages)[number]
const icons={'Dashboard':House,'Scan sheets':ScanLine,'Batch grading':FolderOpen,'Answer key':Layers,'History':Clock3,'Reports':ChartColumn,'Settings':Settings}

export default function App(){
  const [page,setPage]=useState<Page>('Dashboard')
  const [catalog,setCatalog]=useState<Assessment[]>([]),[problem,setProblem]=useState(''),[reload,setReload]=useState(0)
  const [examId,setExamId]=useState(()=>localStorage.getItem('omr.activeExam')||'graphic')
  const [compact,setCompact]=useState(()=>localStorage.getItem('omr.compact')==='true')
  const [batch,setBatch]=useState(''),[resume,setResume]=useState<BatchDetail>()
  const [files,setFiles]=useState<File[]>(),[session,setSession]=useState(0)
  const [legacyId,setLegacyId]=useState('')
  const exam=catalog.find(e=>e.id===examId)??catalog[0]
  useEffect(()=>{const c=new AbortController();api<Assessment[]>('exams',{signal:c.signal}).then(rows=>{setCatalog(rows);setProblem('')}).catch(e=>{if(!c.signal.aborted)setProblem(errorText(e))});return ()=>c.abort()},[reload])
  function newBatch(){setResume(undefined);setFiles(undefined);setSession(s=>s+1)}
  function select(id:string){setExamId(id);localStorage.setItem('omr.activeExam',id);setBatch('');newBatch()}
  const [historyCourse,setHistoryCourse]=useState(''),[historyPath,setHistoryPath]=useState('')
  function history(id=''){setHistoryCourse(exam?.course??'');setHistoryPath('');setBatch(id);setPage('History')}
  function navigate(next:Page){if(next==='History'){setHistoryCourse('');setHistoryPath('');setBatch('')}if(next==='Batch grading'&&page!==next)newBatch();setPage(next)}
  function saved(e:Assessment){setCatalog(old=>[...old.filter(x=>x.id!==e.id),e].sort((a,b)=>a.course.localeCompare(b.course)||a.title.localeCompare(b.title)));select(e.id);setProblem('Answer keys saved.')}
  const desk=page==='Dashboard'
  const scanner=page==='Scan sheets'
  return <div className={'app-layout studio-shell '+(compact?'compact':'')}>
    <aside className="sidebar"><div className="brand"><span className="assessos-mark" aria-hidden="true"/><div><strong>AssessOS</strong><small>Optical mark grading</small></div></div>
      <nav aria-label="Main navigation">{pages.map(p=>{const Icon=icons[p];return <button key={p} className={'nav-button '+(p===page?'active':'')} aria-current={p===page?'page':undefined} onClick={()=>{setProblem('');navigate(p)}}><Icon size={20}/>{p}</button>})}</nav>
      <div className="sidebar-note"><div className="rail-art" aria-hidden="true"><img src="/form20.png" alt=""/><GraduationCap/></div></div></aside>
    <main className="main-content"><header className={desk ? "page-header assessos-header" : "page-header"}>{desk?<span className="assessos-mark" aria-hidden="true"/>:<span className="app-chip"><Cpu/></span>}<div><h1>{desk?<span className="assessos-name">Assess<span>OS</span></span>:page}</h1><small>{desk?'Intelligent Assessment Platform':page==='Batch grading'?'Import sheets, confirm exam codes and save results by batch.':page==='Answer key'?'Manage courses, exams and their answer keys.':'AssessOS'}</small></div></header>
    {problem&&<div role="status" className="catalog-notice">{problem}{!exam&&<button onClick={()=>setReload(v=>v+1)}>Retry</button>}</div>}
    {exam?<div className={desk?'desk-host':'workspace-scroll'}>
      {!desk&&page!=='History'&&page!=='Settings'&&<ExamChooser exam={exam} catalog={catalog} select={select}/>}
      {(desk||scanner)&&<ExamDashboard scanOnly={scanner} openHistory={history} key={exam.id+':'+exam.revision} initialPaper={exam.id==='graphic'?legacyId:undefined} exam={exam} catalog={catalog} changeCourse={select} openExam={()=>navigate('Answer key')} openBatch={()=>navigate('Batch grading')}/>}
      {page==='Answer key'&&<AnswerKeys key={exam.id+':'+exam.revision} exam={exam} catalog={catalog} onSaved={saved} openBatch={()=>navigate('Batch grading')}/>}
      {page==='Batch grading'&&<BatchGrading key={exam.id+':'+session} exam={resume?.exam??exam} resume={resume} initialFiles={files} detect={(id,images)=>{select(id);setFiles(images)}} history={history} fresh={newBatch}/>}
      {(page==='History'||page==='Reports')&&<>
        {page==='History'&&!batch?<CourseHistory key={historyCourse} course={historyCourse} choose={setHistoryCourse}
          open={(examId,batchId,path)=>{select(examId);setHistoryPath(path);setBatch(batchId)}}/>:
        <BatchHistory initialPath={page==='History'?historyPath:''} key={exam.id} exam={exam} selected={batch} select={setBatch} reports={page==='Reports'} resume={b=>{setResume(b);setFiles(undefined);setSession(s=>s+1);setPage('Batch grading')}}/>}
        {page==='History'&&<details className="studio-panel legacy"><summary>Earlier individual submissions (all courses)</summary><HistoryPage/></details>}
        {page==='Reports'&&exam.id==='graphic'&&<details className="studio-panel legacy"><summary>Graphic Design sample report · Original 10-point scale</summary><GraphicWorkspace page={page} paperId={legacyId||'GD001'} select={setLegacyId} openPaper={id=>{setLegacyId(id);navigate('Scan sheets')}}/></details>}
      </>}
      {page==='Settings'&&<section className="studio-panel"><h2>Display</h2><label className="checkline"><input type="checkbox" checked={compact} onChange={e=>{setCompact(e.target.checked);localStorage.setItem('omr.compact',String(e.target.checked))}}/>Compact grade tables</label></section>}
    </div>:!problem&&<p>Loading exam catalog…</p>}
    {!desk&&<footer className="page-actions"><span>AssessOS</span><button onClick={()=>navigate('Reports')}>Reports</button><button onClick={()=>navigate('Dashboard')}>Open dashboard →</button></footer>}
    </main></div>
}
