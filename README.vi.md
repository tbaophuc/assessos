# AssessOS

**Automated Assessment & Grading System**

Ứng dụng web chấm phiếu trắc nghiệm Form20 và Form40. React hiển thị giao diện, FastAPI chạy nhận dạng và SQLite lưu các lô bài chấm trên máy đang chạy ứng dụng.

## Mở trên Windows

Sau khi cài đặt, nhấp đúp **Start-OMR.cmd** trong thư mục chính rồi mở [AssessOS trên máy này](http://127.0.0.1:18608/). Giữ cửa sổ máy chủ mở trong lúc chấm. Nhấn Ctrl+C trong cửa sổ đó để dừng.

## Cài lần đầu sau khi tải project

Cài Python 3.11 và Node.js 22.12 trở lên có npm. Mở PowerShell tại thư mục chứa file này và chạy:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r UI/backend/requirements.txt
npm.cmd --prefix UI/frontend ci
.\Start-OMR.cmd
```

Mỗi máy có dữ liệu chấm riêng tại `outputs/web_submissions/`. Để cả nhóm cùng xem một lịch sử, mọi người cần kết nối tới cùng một máy chủ OMR.

## Chấm thử một bài trong hai phút

1. Mở **Scan sheets**, chọn môn **Big Data**, mã đề **201**.
2. Trong **Practice sheet**, chọn **BD001** rồi bấm **Grade & save**. AssessOS tạo một batch chứa bài vừa chấm.
3. Với bộ đáp án mẫu ban đầu, kết quả là **18/20 câu đúng**. Điểm tương ứng là **9/10** hoặc **90/100**, tùy thang điểm đã lưu cho kỳ thi.
4. Bấm **View saved submission** để mở batch. Chọn tên phiếu để xem ảnh đã đánh dấu và điểm từng câu. Dùng **Show original sheet** để đối chiếu với ảnh gốc.

## Chấm một kỳ thi của bạn

### 1. Thiết lập môn, mã đề và thang điểm

Mở **Answer key**. Chọn môn và kỳ thi đã có, hoặc bấm **New course or exam**, nhập tên môn, tên kỳ thi và chọn Form20 hay Form40. Chọn **Score scale** là 10 hoặc 100 điểm.

- Với đề chung, chọn **No exam code** rồi nhập một bộ đáp án.
- Với nhiều mã đề, nhập mã đầu tiên, sau đó dùng **+ Add exam code** để thêm bộ đáp án riêng cho mỗi mã.
- Điền A–D cho từng câu hoặc dùng **Paste a complete answer key** rồi bấm **Apply to current key**. Điền đủ 20 hoặc 40 câu cho từng mã rồi chọn **Save answer keys**.

### 2. Chuẩn bị ảnh và chọn cách nhập

Chọn đúng mẫu phiếu mà kỳ thi đã cấu hình. AssessOS đọc JPG/PNG, tối đa **10 MiB và 25 triệu pixel mỗi ảnh**. Với ảnh chụp, để giấy đúng chiều và lấy đủ bốn góc. Chỉ bật *already aligned* cho ảnh đã căn theo đúng tọa độ của template 1200 × 1700 px. Một ảnh chỉ được đổi kích thước về 1200 × 1700 vẫn có thể lệch ô.

| Tình huống | Thao tác |
|---|---|
| Chấm một phiếu | **Scan sheets** → **Upload image** hoặc **Camera** → kiểm tra mã đề → **Grade & save**. |
| Chấm cả lớp | **Batch grading** → đặt **Batch name** → **Choose folder** hoặc **Choose images** → chọn các dòng cần chấm. |
| Thử dữ liệu đi kèm | Chọn môn trong **Batch grading** rồi bấm **Load … sample sheets**. Ứng dụng chọn chế độ ảnh đã căn cho bộ mẫu. |

Với lớp có nhiều mã đề, có thể xếp ảnh theo thư mục, ví dụ `phieu/201/BD001.png` và `phieu/202/BD002.png`. **Kiểm tra cột Exam code trước khi chấm**. Nếu chưa xác định được mã, chọn ở từng dòng hoặc dùng **Default exam code**. Với phiếu không ghi mã, hãy kiểm tra **Answer key for uncoded sheets** khi tùy chọn này xuất hiện. Mã đề ở bước này đến từ cấu hình và lựa chọn khi nhập ảnh.

### 3. Lưu, tiếp tục và xuất điểm

Bấm **Grade & save**. Mỗi phiếu chấm thành công được lưu riêng vào SQLite. Nếu dừng giữa chừng, vào **Reports**, chọn môn và batch, bấm **Resume batch** rồi chọn lại ảnh còn thiếu hoặc nạp lại đúng bộ mẫu. Giữ tên và đường dẫn tương đối của ảnh để hệ thống ghép đúng bài.

Trong **History**, mở thư mục môn để xem các bài đã chấm, điểm theo thang của từng batch và ngày giờ chấm trên máy đang xem. Chọn tên bài để mở batch cùng phiếu tương ứng. Trong **Reports**, chọn môn → kỳ thi → batch. Bấm tên phiếu để xem ảnh gốc, ảnh đánh dấu và **Question-by-question result**. Dùng **Export Excel**, **Export CSV** hoặc **Print / Save PDF** để xuất batch đang xem. Mỗi batch giữ phiên bản đáp án và thang điểm tại thời điểm tạo, kể cả khi bạn sửa kỳ thi sau đó.

## Dữ liệu mẫu đi kèm

| Môn | Mẫu | Số phiếu | Đặc điểm |
|---|---|---:|---|
| [Big Data](exam_folders/Big_Data_Form20/README.md) | Form20 | 38 | Hai mã 201 và 202 |
| [Data Science and Artificial Intelligence](exam_folders/Data_Science_and_Artificial_Intelligence_Form20/README.md) | Form20 | 30 | Một đáp án chung, không có mã đề; điểm từ 1,5 đến 10 |
| [Graphic Design](exam_folders/Graphic_Design_Form40/README.md) | Form40 | 40 | Bốn mã 001–004 |
| [Marketing Research](exam_folders/Marketing_Research_Form40/README.md) | Form40 | 35 | Một mã 101 |
| [Machine Learning](exam_folders/Machine_Learning_Form40/README.md) | Form40 | 30 | Đề chung; bốn phiếu có dấu tô lệch |

Các bộ trên dùng ảnh giả lập đã căn sẵn. Khi nghiệm thu với giấy thật, dùng ảnh gốc chụp hoặc scan và so sánh với kết quả chấm tay để kiểm tra cả bước căn chỉnh.

## Một phiếu đi qua hệ thống như thế nào?

| Bước | Xử lý trong code | Kết quả |
|---|---|---|
| 1. Tải cấu hình | React gọi `GET /api/exams`. FastAPI đọc bảng `assessments` trong SQLite. Danh mục mẫu được khởi tạo từ `exam_folders/`. | Giao diện có đúng form, mã đề, đáp án và thang điểm của môn. |
| 2. Tạo batch | `POST /api/batches` kiểm tra phiên bản cấu hình và mã đáp án, lưu bản chụp kỳ thi vào `grading_batches`, tạo danh sách phiếu trong `batch_papers`. | Các phiếu trong cùng batch dùng nhất quán một phiên bản cấu hình. |
| 3. Chuẩn hóa ảnh | `POST /api/batches/{id}/grade` nhận từng ảnh. Với ảnh thô, `process_sheet()` tìm khung và căn thẳng. Với ảnh đã căn, backend dùng ảnh tại tọa độ hiện có. | Ảnh phù hợp với template đã chọn. |
| 4. Nhận dạng | `recognize_aligned_sheet()` đọc vùng A–D của từng câu, đo tỷ lệ tô và trả trạng thái `VALID`, `BLANK`, `MULTIPLE` hoặc `UNCERTAIN`. | Mỗi câu có lựa chọn nhận dạng hoặc trạng thái cần đối chiếu. |
| 5. Tính và lưu điểm | `grade_answers()` so với đáp án của mã đề. Điểm = số câu đúng × thang điểm / số câu. Backend vẽ ảnh đánh dấu, lưu kết quả từng câu, điểm, trạng thái và thời điểm vào `batch_papers`; ảnh gốc nằm trong `batch_originals`. | Phiếu có thể mở lại sau khi tắt app. |
| 6. Tra cứu | History và Reports đọc batch cùng các phiếu đã lưu qua API. | Xem hoặc xuất đúng kết quả của lần chấm đó. |

## Vận hành và xử lý sự cố

- **Không mở được localhost:** chạy lại `Start-OMR.cmd`, xem thông báo trong cửa sổ và thử [API health](http://127.0.0.1:18608/api/health). Nếu thiếu Python hoặc thư viện frontend, thực hiện lại bước cài đặt lần đầu.
- **Nút chấm batch chưa bật:** kiểm tra tên batch, có ít nhất một ảnh được chọn và mỗi dòng đã có mã đề hoặc đáp án cho phiếu không mã.
- **Điểm bất thường:** mở ảnh đã đánh dấu, đối chiếu đúng mẫu 20/40, mã đề, chiều giấy và tùy chọn *already aligned*. Một câu `UNCERTAIN` có thể là dấu tô lệch hoặc quá mờ.
- **Dùng chung trong mạng nội bộ tin cậy:** trên máy chủ, xem địa chỉ IPv4 bằng `ipconfig`, rồi chạy `.\Start-OMR.cmd -ListenAddress 192.168.1.25 -Port 18609` (thay IP ví dụ bằng IP của máy). Thành viên cùng mạng mở địa chỉ mà launcher in ra. Giữ máy chủ hoạt động; bản hiện tại cho người kết nối xem kết quả và sửa đáp án mà không cần đăng nhập.
- **Sao lưu và chuyển máy:** dừng các tiến trình AssessOS đang dùng chung database, sao chép toàn bộ `outputs/web_submissions/`, rồi khôi phục thư mục này trên máy đích trước khi mở app. Nếu đặt biến `OMR_WEB_DATA`, dùng thư mục mà biến này trỏ tới. Dữ liệu chấm của người dùng được loại khỏi Git.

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

Tài liệu bàn giao ngày 30/11/2026 nằm tại [docs/HANDOFF_GPTPLUS.md](docs/HANDOFF_GPTPLUS.md). Hai demo dòng lệnh nằm tại `scripts/demo_b05.py` và `scripts/demo_omr.py`.
