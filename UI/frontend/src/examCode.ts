export const NO_EXAM_CODE = 'No exam code'

export function displayExamCode(code: string) {
  // Older submissions used the Vietnamese label as the stored exam code.
  return code === 'Không có mã đề' ? NO_EXAM_CODE : code
}
