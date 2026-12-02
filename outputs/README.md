# Hiểu cấu trúc output OMR

Cập nhật: 23/11/2026. Thư mục này chứa kết quả demo và batch smoke test.
Ảnh đầu vào nằm ở `dataset/`, `samples/`; báo cáo accuracy nằm ở `reports/`.
Các đường dẫn trong phần cây dưới đây tính từ project root.

## 1. Cấu trúc chính

### Bộ ví dụ điểm cao (bổ sung 23/11/2026)

`outputs/high_score_tests/<timestamp>/` có 6 ca: 8; 8,5; 9; 9,5; 10 điểm và
một ca 8 điểm gồm 16 đúng, 1 sai đáp án, 1 bỏ trống, 1 tô nhiều, 1 mơ hồ.
Mỗi ca có `expected.json` ghi đáp án/trạng thái/điểm dự kiến được lập trước
nhận dạng; hai thư mục `aligned/` và `raw/` chứa input.png, recognition.json,
grading.json, graded_sheet.png. Raw được tạo với phối cảnh mô phỏng.
Ở gốc run có summary.csv so điểm thực tế với dự kiến và run_config.json.

Chạy từ project root: `python -m scripts.demo_high_scores`.
Lệnh tạo run mới, không thay Development/Holdout, key hay ngưỡng hiện hành.
Test tự động: `python -m pytest tests/test_high_scores.py -q` (12 trường hợp).

Các bài điểm cao được chủ ý tô khớp demo key; chúng kiểm tra tính đúng của
luồng nhận dạng/chấm/hiển thị, không phải bộ đo accuracy độc lập. Dataset cũ
tạo lựa chọn ngẫu nhiên độc lập với key, vì vậy điểm thấp không tự chứng minh
nhận dạng kém. Không chỉnh key hoặc điểm output để tạo kết quả đẹp.

```text
outputs/
├── README.md
├── recognition/
│   └── results.json             # Máy đọc được gì ở từng câu?
├── grading/
│   └── results.json             # Đối chiếu key: đúng/sai và tổng điểm
├── review/
│   ├── results.json             # Raw, correction và kết quả sau sửa
│   └── question_XX.png          # Ảnh cắt cả hàng A–D để kiểm tra
├── graded_images/
│   ├── graded_sheet.png         # Phiếu đánh dấu của lần demo gần nhất có visualize
│   ├── mixed_demo.png           # Ví dụ dấu tô giả lập do demo visualization tạo
│   ├── mixed_demo_results.json  # Dữ liệu của ví dụ mixed_demo
│   └── ...                     # Ảnh và log minh họa được lưu từ trước
└── batch_tests/
    └── synthetic/
        └── 20261121_000630_147792/
            ├── run_config.json
            ├── summary.csv
            ├── dev_01/ ... dev_10/
            └── hol_01/ ... hol_10/
```

Các `test_log.txt`, `demo_log.txt`, `blank_sheet.png`, `review_demo.png` là
artefact đã lưu từ trước; không phải mọi lệnh đều tạo lại các file đó. Có thể
chỉ xuất hiện một phần cây nếu chưa chạy chức năng tương ứng.

## 2. recognition — kết quả nhận dạng

`recognition/results.json` là danh sách record theo số câu. Ví dụ minh họa:

```json
{
  "question": 1,
  "answer": "B",
  "status": "VALID",
  "fill_ratios": {"A": 0.02, "B": 0.90, "C": 0.01, "D": 0.0},
  "marked_choices": ["B"],
  "margin": 0.88,
  "needs_review": false
}
```

| Trường | Ý nghĩa |
|---|---|
| question | Số câu, bắt đầu từ 1 |
| answer | Đáp án máy chọn; null khi không VALID |
| status | VALID, BLANK, MULTIPLE hoặc UNCERTAIN |
| fill_ratios | Tỷ lệ pixel mực của bốn ô |
| marked_choices | Các ô đạt ngưỡng tô rõ; không gồm mọi dấu mờ nhìn thấy |
| margin | Chênh lệch hai tỷ lệ lớn nhất, không phải xác suất |
| needs_review | Gợi ý kiểm tra khi UNCERTAIN |

File này trả lời **học sinh tô gì**, chưa nói đáp án đó đúng với đề hay không.

## 3. grading — kết quả chấm trước review

`grading/results.json` có số câu, correct/wrong, blank/multiple/uncertain,
provisional_score, final_score, needs_review và danh sách `items` từng câu.
Mỗi item có đáp án đọc được, đáp án chuẩn, trạng thái, result và points.

- VALID khớp key → CORRECT; các trường hợp còn lại → WRONG.
- Form20 thang 10: mỗi câu đúng 0,5 điểm.
- `correct + wrong = 20`; blank/multiple/uncertain là tập con của wrong.
- final_score có ngay; needs_review không khóa điểm.

Trong `scripts/demo_omr.py`, file này được ghi **trước khi áp dụng correction**.
Muốn xem điểm sau sửa, đọc `review/results.json` → `grade`.

## 4. review — dữ liệu giáo viên sửa

`review/results.json` có:

| Trường | Nội dung |
|---|---|
| raw_recognitions | Nhận dạng gốc của máy |
| effective_recognitions | Kết quả sau áp dụng quyết định giáo viên |
| corrections | Lịch sử của lần áp dụng: câu, giá trị cũ/mới, lý do và metadata nếu có |
| original_grade | Điểm trước sửa |
| grade | Điểm sau sửa |

Các `question_XX.png` là ảnh crop từ aligned, bao gồm cả bốn ô A–D. Demo xuất
crop cho câu được sửa và câu raw cần review. Ratios/margin/marked_choices vẫn
là evidence máy, không được thay bằng giá trị giả để khớp lựa chọn giáo viên.

Đây là output review ở mức file, **chưa phải lịch sử sửa đã lưu trong SQLite**.
`configs/corrections_demo.json` chỉ minh họa, không phải quyết định chấm bài thật.

## 5. graded_images — xem kết quả bằng mắt

`graded_sheet.png` dùng ảnh aligned để vẽ đúng xanh, sai đỏ và bảng điểm.
Câu đã review có ký hiệu R. Nếu lệnh có corrections, ảnh phản ánh điểm sau review;
nếu không, ảnh phản ánh kết quả máy. Với Form20, output thường 1200×1890 pixel.

Không dùng ảnh đã vẽ chú thích làm input nhận dạng. Các ảnh mixed/blank/review
demo không chứng minh chất lượng nhận dạng trên giấy thi thật.

## 6. batch_tests — nhiều bài trong một lần chạy

Mỗi run có thư mục timestamp dạng `YYYYMMDD_HHMMSS_microseconds`, ví dụ
`20261121_000630_147792`. Timestamp lấy từ đồng hồ máy chạy script.
Nguồn synthetic nằm ở `synthetic/`; nguồn ảnh ngoài qua tùy chọn member_d sẽ
tạo `member_d/` khi chạy, không mặc định đã tồn tại hay đúng template.

```text
<run_timestamp>/
├── run_config.json        # Nguồn, split, mode, template, config và key lúc chạy
├── summary.csv            # Một dòng mỗi phiếu, gồm trạng thái và điểm
└── <sheet_id>/
    ├── recognition.json   # Nhận dạng gốc
    ├── grading.json       # Chấm bằng key của run
    ├── graded_sheet.png   # Ảnh kết quả
    └── error.json         # Chỉ sinh khi có lỗi được script bắt
```

`summary.csv` chứa sheet_id, split, profile, image, state, correct, wrong,
blank, multiple, uncertain, final_score, error. `state=OK` nghĩa là xử lý thành
công, **không có nghĩa nhận dạng đúng ground truth**. Điểm là điểm bài so với
answer key; không phải accuracy của thuật toán.

Nếu `state=ERROR`, xem error.json. Có thể còn file đã ghi một phần trước lỗi
(ví dụ ghi JSON xong nhưng lưu ảnh thất bại); không chỉ nhìn file tồn tại để kết
luận phiếu thành công. Batch không tự áp dụng correction.

Run hiện có `20261121_000630_147792` dùng split=all, gồm cả Development và
Holdout, cấu hình cũ blank=.10. Vì vậy không coi output này là kết quả cấu hình
hiện hành blank=.08, hoặc coi Holdout chưa từng được xử lý trước C11. Giữ run
này làm bằng chứng lịch sử; chưa xác định dự đoán cũ từng được dùng tuning không.

## 7. Các output liên quan nằm ngoài thư mục này

| Đường dẫn từ project root | Vai trò |
|---|---|
| output_b05/aligned.png, binary.png | Fixture tham chiếu B được test/script đọc; không xóa như output tạm |
| output_b06/FORM20-DEMO-01_overlay.png | Overlay vị trí ROI của B |
| reports/c07_baseline_20261122/ | Baseline Development và cấu hình lúc đo |
| reports/c08_development/ | Grid tuning, cấu hình ứng viên và dự đoán Development |
| reports/c11_holdout/ | Cấu hình khóa, dự đoán, metrics và hash input C11 |

SQLite và JSON của `save_new_submission` được lưu theo `db_path`/`archive_dir`
caller truyền, không có đường dẫn cố định trong outputs. `scripts.demo_database`
dùng thư mục tạm và dọn sau khi chạy. Archive JSON của adapter đầy đủ hơn
recognition/results.json: có metadata, template/config, key, grade và payload DB.

## 8. Lệnh tạo output và lưu ý ghi đè

Chạy từ `D:\OMR_grading_system` bằng Python trong môi trường project:

```powershell
# Chỉ nhận dạng → recognition/results.json
python scripts/demo_omr.py

# Nhận dạng + chấm + ảnh kết quả
python scripts/demo_omr.py --answer-key configs/answer_key.json --visualize

# Thêm correction minh họa → review/results.json và ảnh sau review
python scripts/demo_omr.py --answer-key configs/answer_key.json --corrections configs/corrections_demo.json --visualize

# Tạo ví dụ dấu tô nhân tạo
python -m scripts.demo_visualization

# Smoke test Development, tạo run timestamp mới
python -m scripts.batch_test --source synthetic --split development
```

Demo đơn ghi đè tên file cố định. Những file không được ghi trong lần mới vẫn
có thể còn từ lần cũ: chạy chỉ recognition không làm mới grading/review/ảnh;
crop của lần review cũ cũng có thể còn. Vì vậy không mặc định mọi file dưới
outputs thuộc cùng một lần chạy. Sao lưu cả bộ nếu cần giữ mốc đối chiếu.

Batch tạo thư mục mới mỗi lần, không ghi đè run trước. Muốn xem nhanh một run:
**run_config.json → summary.csv → ảnh của phiếu → recognition.json/grading.json**.
Chỉ chạy lại batch khi có mục đích; không cần chạy Holdout để xem cấu trúc.

## 9. Có thể dọn gì?

Các ảnh/file demo có thể tạo lại bằng lệnh tương ứng, nhưng chỉ xóa khi không
cần lịch sử. Log và ảnh minh họa cũ không nhất thiết được tự tạo lại bởi CLI.
Giữ batch có Holdout đã nêu, fixture output_b05 và toàn bộ bằng chứng C07–C11.
Không coi dữ liệu SQLite/JSON của bài thi thật là output dùng một lần.
