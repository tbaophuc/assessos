# OMR Assessment Studio

Ứng dụng web chấm phiếu trắc nghiệm Form20 và Form40. React hiển thị giao diện, FastAPI chạy nhận dạng và SQLite lưu các lô bài chấm trên máy đang chạy ứng dụng.

## Mở trên Windows

Sau khi cài đặt, nhấp đúp **Start-OMR.cmd** trong thư mục chính rồi mở [OMR Assessment Studio trên máy này](http://127.0.0.1:18608/). Giữ cửa sổ máy chủ mở trong lúc chấm. Nhấn Ctrl+C trong cửa sổ đó để dừng.

## Cài lần đầu sau khi tải project

Cài Python 3.11 và Node.js 22.12 trở lên có npm. Mở PowerShell tại thư mục chứa file này và chạy:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r UI/backend/requirements.txt
npm.cmd --prefix UI/frontend ci
.\Start-OMR.cmd
```

Mỗi máy có dữ liệu chấm riêng tại `outputs/web_submissions/`. Để cả nhóm cùng xem một lịch sử, mọi người cần kết nối tới cùng một máy chủ OMR.

## Tìm đúng thư mục

| Cần tìm | Vị trí và mục đích |
|---|---|
| Giao diện đang chạy | `UI/frontend/src/main.tsx` khởi tạo React. `App.tsx` nối Dashboard, Scan sheets, Batch grading, Answer key, History và Reports. |
| API và lưu bài | `UI/backend/main.py` đọc ảnh, gọi nhận dạng và tạo ảnh đánh dấu. `assessments.py` quản lý môn, đáp án, batch và kết quả trong SQLite. |
| Xử lý ảnh và chấm | `core/image_pipeline.py` căn chỉnh ảnh thô. `core/integration.py` nhận dạng trên ảnh đã căn. `core/grading.py` so với đáp án và tính điểm. `utils/visualization.py` vẽ kết quả. |
| Vị trí ô tô | `configs/sheet_template.json` cho Form20 và `configs/sheet_template_40.json` cho Form40. Ảnh minh họa hai form trên giao diện nằm tại `UI/frontend/public/form20.png` và `form40.png`. |
| Quy tắc chấm | `configs/omr.json` chứa ngưỡng nhận dạng và cấu hình mặc định. Trong ứng dụng, chọn thang 10 hoặc 100 cho từng kỳ thi tại **Answer key**. Điểm mỗi câu đúng bằng thang điểm chia số câu. |
| Đề, đáp án và bài mẫu | `exam_folders/` chứa một thư mục cho mỗi môn. `dataset.json` khai báo đáp án và danh sách phiếu mẫu, `phieu/` chứa ảnh. Xem README từng môn để biết các tệp bổ sung. Ví dụ đề chữ của Marketing Research là `Marketing_Research_Form40/de_thi_101.md`. |
| Dữ liệu chấm thật | Mặc định là `outputs/web_submissions/submissions.db`. Web đọc đáp án đã lưu trong SQLite. Khi tạo batch, ứng dụng lưu phiên bản đáp án và thang điểm để tra cứu sau này. |
| Công cụ và dữ liệu kiểm thử | `tests/` kiểm tra thuật toán và tích hợp; `UI/backend/tests/` kiểm tra lưu batch. `dataset/`, `samples/`, `output_b05/` và `output_b06/` chứa đầu vào hoặc kết quả đối chiếu. `scripts/` chứa công cụ chạy thử, đánh giá và xuất kết quả. |
| Bàn giao và báo cáo | `docs/` mô tả thuật toán, database và luồng xử lý. `reports/` lưu các lần đánh giá; `outputs/` còn chứa sản phẩm demo, trong đó có PDF Form40 và Form120. Web hỗ trợ chấm Form20 và Form40. |

## Luồng của một bài thi

1. Chọn môn và thiết lập đáp án theo mã đề, mẫu phiếu, thang điểm trong **Answer key**.
2. Dùng **Scan sheets** cho một ảnh hoặc **Batch grading** cho cả thư mục. Chỉ chọn *already aligned* với ảnh đã căn đúng khung 1200 × 1700.
3. FastAPI chuẩn hóa ảnh, nhận dạng từng ô, đối chiếu đáp án của mã đề và tạo ảnh chấm. Khi dùng **Grade & save**, ứng dụng lưu ảnh gốc, ảnh đánh dấu, điểm và từng câu vào batch.
4. Mở **History** để đối chiếu lại bài hoặc **Reports** để xuất bảng điểm theo batch.
