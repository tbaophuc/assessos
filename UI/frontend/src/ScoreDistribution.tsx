import { useEffect, useState } from 'react'
import { api,errorText,type BatchSummary,type BatchDetail,type Assessment } from './assessments'

export default function ScoreDistribution({exam,sample}:{exam:Assessment;sample:number[]}) {
  const [batch,setBatch]=useState<BatchDetail|null>()
  const [error,setError]=useState('')
  useEffect(()=>{
    const c=new AbortController()
    async function load(){
      const batches=await api<BatchSummary[]>('batches?exam_id='+encodeURIComponent(exam.id),{signal:c.signal})
      const latest=batches.find(b=>b.total>1 && b.graded===b.total)
      const detail=latest?await api<BatchDetail>('batches/'+latest.id,{signal:c.signal}):null
      if(!c.signal.aborted)setBatch(detail)
    }
    load().catch(e=>{if(!c.signal.aborted)setError(errorText(e))})
    return ()=>c.abort()
  },[exam.id])
  if(error)return <p className="chart-empty">{error}</p>
  if(batch===undefined)return <p className="chart-empty">Loading scores…</p>
  const size=batch?.exam.size??exam.size
  const correct=batch?batch.papers.flatMap(p=>p.correct===null?[]:[p.correct]):sample
  if(!correct.length)return <p className="chart-empty">Complete a class batch to see its distribution.</p>
  const scores=correct.map(n=>exam.max_score*n/size)
  return <Histogram scores={scores} max={exam.max_score} source={batch?.name??'Sample reference'}/>
}

function Histogram({scores,max,source}:{scores:number[];max:number;source:string}) {
  const width=max/10
  const counts=Array<number>(10).fill(0)
  for(const value of scores) counts[Math.min(9,Math.floor(value/width))]++
  const percents=counts.map(count=>100*count/scores.length)
  const ceiling=Math.ceil(Math.max(...percents)/10)*10
  const fmt=(v:number)=>v.toLocaleString('en-US',{maximumFractionDigits:1})
  return <figure className="distribution" aria-label={'Class score distribution, '+source}>
    <div className="distribution-axis"><span>{ceiling}%</span><span>{ceiling/2}%</span><span>0%</span></div>
    <div className="distribution-plot">
      <svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none" role="img"
        aria-label={'Percentage of the class by score range, 0 to '+max}>
        {percents.map((v,i)=><rect key={i} x={i*10+0.35} width="9.3" y={100-100*v/ceiling} height={100*v/ceiling} fill="#8dc4e8">
          <title>{i*width} ≤ score {i===9?'≤':'<'} {(i+1)*width} · {fmt(v)}%</title></rect>)}
      </svg>
    </div>
    <div className="distribution-labels">{[0,2,4,6,8,10].map(i=><span key={i}>{i*width}</span>)}</div>
    <figcaption className="distribution-caption" title={source}>{source} · Score (/{max})</figcaption>
  </figure>
}
