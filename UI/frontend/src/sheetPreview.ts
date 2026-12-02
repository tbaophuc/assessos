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
