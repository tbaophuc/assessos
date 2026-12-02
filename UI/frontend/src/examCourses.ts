import bigData from '../../../exam_folders/Big_Data_Form20/dataset.json'
import dataScience from '../../../exam_folders/Data_Science_and_Artificial_Intelligence_Form20/dataset.json'
import graphic from '../../../exam_folders/Graphic_Design_Form40/dataset.json'
import marketing from '../../../exam_folders/Marketing_Research_Form40/dataset.json'
import machineLearning from '../../../exam_folders/Machine_Learning_Form40/dataset.json'

export const courses = {
    'data-science-ai': {name:'Data Science and Artificial Intelligence',folder:'Data_Science_and_Artificial_Intelligence_Form20',size:20,data:dataScience,codeFolders:false},
    graphic: {name:'Graphic Design',folder:'Graphic_Design_Form40',size:40,data:graphic,codeFolders:true},
    marketing: {name:'Marketing Research',folder:'Marketing_Research_Form40',size:40,data:marketing,codeFolders:false},
    'big-data': {name:'Big Data',folder:'Big_Data_Form20',size:20,data:bigData,codeFolders:true},
    'machine-learning': {name:'Machine Learning',folder:'Machine_Learning_Form40',size:40,data:machineLearning,codeFolders:false},
  }

export type CourseId = keyof typeof courses
export function paperPath(course: CourseId, paper: {id:string; code:string}) {
  return (courses[course].codeFolders ? paper.code + '/' : '') + paper.id + '.png'
}
export function courseForPath(path: string): CourseId | undefined {
  const parts = path.split('/')
  const parent = parts.at(-2)
  const stem = parts.at(-1)?.replace(/\.(png|jpe?g)$/i, '').toUpperCase()
  const ids = Object.keys(courses) as CourseId[]
  const named = ids.find(id => parts.some(part => part.toLowerCase() === courses[id].folder.toLowerCase()))
  if (named) return named
  const byCode = ids.filter(id => parent && Object.hasOwn(courses[id].data.keys, parent))
  if (byCode.length === 1) return byCode[0]
  return ids.find(id => courses[id].data.students.some(s => s.id === stem))
}
