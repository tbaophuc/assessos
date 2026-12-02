# Source Member A — đối chiếu ngày 27/11/2026

Repository: https://github.com/nguyenbaoloc05/omr-web-app
Branch main, snapshot commit `8d2d4cf87f614b02fea3bc30d55b11a3a640ed5b`.
Bản clone riêng: `archive/external/member_a_20261127/`.
Đã đọc source; chưa cài dependencies, chạy UI hoặc ghép vào project chính.

## Hiện có

- Streamlit app.py điều hướng bốn trang: dashboard, upload, answer key, results.
- Upload JPG/PNG, kiểm tra định dạng PIL, EXIF transpose, chuyển RGB, lưu PIL Image
  vào session_state.sheet_image và tên file vào sheet_filename.
- Nhập môn/title/mã đề và key 20 câu A–D. Lưu answer_key dạng dict khóa int trong
  session; exam_info có subject/title/code. Không cần JSON upload để nhập key.
- Khi đổi key/thông tin đề hoặc thay ảnh, xóa ảnh/kết quả cũ tương ứng.
- Results hiện giả lập chọn A cả 20 câu. Chưa gọi bất kỳ module B/C/D nào.

## Điểm tích hợp C05

1. Chuyển PIL RGB sang NumPy BGR hoặc grayscale trước khi gọi B. Không đưa RGB
   vào API hiểu là BGR; EXIF transpose không chứng minh đúng hướng Form20.
2. B process_sheet trả aligned/binary; cần hiển thị aligned và có xác minh
   hướng/template trước strict recognize_aligned_sheet. Chưa có tự động verification.
3. Thay student_answers giả lập bằng raw recognition; dùng grade_answers và key
   từ session. Hiển thị status bên cạnh CORRECT/WRONG và ảnh graded BGR.
4. Giữ raw/aligned/grade theo từng submission; thêm tất cả state mới vào reset
   callbacks. Streamlit rerun không được tự tạo nhiều bản ghi DB của cùng bài.
5. Bổ sung submission_id, source image lưu thật, template/key version và DB path
   rõ ràng. exam_info.code có thể làm exam_code sau validation. Chưa có lưu key
   hoặc version handling trong A. Không dùng filename làm ID duy nhất.
6. Gọi adapter save-new C→D sau xác minh; UNCERTAIN không chặn điểm/lưu theo policy.
   Review UI/history là phần riêng; không đưa effective records vào save-new API.
7. Requirements A là danh sách pin nhiều package, có NumPy khác môi trường C11.
   Chưa kiểm chứng tương thích; không cài đè requirements A vào .venv đang dùng
   trước khi thống nhất môi trường tích hợp.

Source A đã có, nên trở ngại “chưa có link/source A” trong handoff cũ được giải quyết.
Chưa được phép coi C05 end-to-end hoàn thành chỉ từ việc tải/đọc repository.
