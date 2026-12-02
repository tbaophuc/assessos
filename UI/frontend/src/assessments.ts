import { courses, type CourseId } from './examCourses'

export type Assessment = { id:string; course:string; title:string; size:number; max_score:10|100; keys:Record<string,string[]>; revision:number }
export type BatchSummary = {id:string; name:string; created_at:string; total:number; graded:number; errors:number; average:number|null}
export type SavedPaper = {path:string; code:string; answer_code:string; status:'graded'|'error'|'pending'; error:string|null; score:number|null; correct:number|null; graded_at:string|null}
export type BatchDetail = {id:string; name:string; exam:Assessment; papers:SavedPaper[]}
export function sampleId(exam:Assessment):CourseId | undefined {
  if (!Object.hasOwn(courses,exam.id)) return
  const id=exam.id as CourseId
  if(courses[id].size===exam.size) return id
}
export async function api<T>(url:string, init?:RequestInit):Promise<T> {
  const response=await fetch('/api/'+url,init)
  if(!response.ok){
    const data=await response.json().catch(()=>null)
    throw Error(typeof data?.detail==='string'?data.detail:'Request failed ('+response.status+').')
  }
  return response.json()
}
export function jsonRequest(method:string,value:unknown):RequestInit {
  return {method,headers:{'Content-Type':'application/json'},body:JSON.stringify(value)}
}
export const errorText=(e:unknown)=>e instanceof Error?e.message:'Could not reach the server.'
export function examTitle(exam:Assessment) {
  return Object.hasOwn(courses,exam.id) && exam.title === 'Practice exam' ? '' : exam.title
}
export function examLabel(exam:Assessment) {
  return [exam.course,examTitle(exam)].filter(Boolean).join(' · ')
}
export function batchName() {return 'Grading · '+new Date().toLocaleString()}

