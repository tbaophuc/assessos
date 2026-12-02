import data from '../../../exam_folders/Graphic_Design_Form40/dataset.json'

export const keys: Record<string, string[]> = data.keys
export const papers = data.students
export const codes = Object.keys(keys)
export const format = (value: number) => value.toLocaleString('en-US', { maximumFractionDigits: 2 })

export function exportResults() {
  const lines = ['Candidate ID,Exam code,Correct answers,Questions,Score,Max score']
  for (const p of papers) lines.push([p.id, p.code, p.correct, 40, p.score, 10].join(','))
  const url = URL.createObjectURL(new Blob(['\uFEFF' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' }))
  const link = document.createElement('a')
  link.href = url
  link.download = 'Graphic-Design-results.csv'
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

