# OMR Grading System — handoff tổng quát cho GPT Plus tiếp theo

## Tiến độ hiện hành · 30/11/2026

Dùng mục này cho trạng thái hiện tại. Bảng C01–C14 và các ghi chú bên dưới ghi lại các mốc bàn giao trước đó.

| Hạng mục | Trạng thái và bằng chứng |
|---|---|
| C05 · Member A | Bản hiện tại nằm trực tiếp ở [UI/frontend](../UI/frontend) (React + TypeScript) và [UI/backend](../UI/backend) (FastAPI). Trang chấm xem trước ảnh và gửi multipart qua proxy Vite tới FastAPI. API có `GET /api/health` và `POST /api/sheets/inspect` để kiểm tra JPG/PNG, trả tên file, định dạng và kích thước. Đã thử trên Chrome với ảnh hợp lệ, ảnh hỏng, đổi và xóa ảnh. FastAPI đã gọi pipeline B/C qua POST /api/sheets/grade. Chrome chấm Form20 mẫu 19/20, 9,5/10; đủ 20 câu khớp kết quả tham chiếu. Lưu bài qua web còn mở. |
| C05/C09/C10 · Form20 | Đã kiểm tra lưu bài vào SQLite, sửa đáp án có lý do, chấm lại, mở lại lịch sử và xuất ảnh từ bản đã lưu. [Adapter](../core/db_adapter.py) · [Xuất phiếu](../scripts/export_saved_sheet.py). |
| Demo Form40 và Form120 | Đã kiểm tra ảnh trắng và ảnh tô bằng phần mềm từ hai PDF. Phiếu tô mẫu đạt 36/40 và 108/120, cùng 9/10. Hai demo dùng template và khóa đáp án riêng. Adapter, repository và schema SQLite vẫn giới hạn 20 câu. [Form40](../outputs/Form40_VI_6SBD) · [Form120](../outputs/Form120_VI). |
| C12/C13 · Tài liệu | Đã có tài liệu thuật toán và [hai sơ đồ Member C / toàn hệ thống](../docs/flowchart_member_c_va_he_thong.md) thể hiện React, FastAPI và phần tích hợp còn thiếu. |
| Kiểm thử và C14 | Ngày 30/11 chạy lại bộ test Python: **246 đạt, 1 lỗi** tại `tests/test_answer_detection.py::test_b_pipeline` (ảnh nhị phân khác ảnh tham chiếu). C14 còn chờ luồng web hoàn chỉnh và dữ liệu giấy thật có nhãn. |

### Thứ tự triển khai đề xuất

1. **[x] A · Gửi ảnh từ React đến FastAPI.** Đã kiểm tra trên Chrome qua proxy Vite: hiển thị kích thước do API trả về, lỗi file hỏng, đổi ảnh khi yêu cầu trước còn chờ và xóa ảnh.
2. **A/B/C · Chấm một bài Form20 qua web.** Chốt dữ liệu trao đổi gồm ảnh, mẫu phiếu, mã đề và phiên bản đáp án; giữ bước xác minh hướng và mẫu. Đối chiếu 20 kết quả và tổng điểm giữa web và CLI cho cùng một đầu vào. Kiểm tra thêm hai mã đề cùng 20 câu nhưng khác đáp án.
3. **A/C/D · Lưu và duyệt trên web.** Gọi lại backend hiện có để lưu, mở và sửa một bài Form20. Tải lại trang phải thấy điểm mới, đáp án gốc và lý do sửa. Thử tình huống hai người cùng mở một phiên bản bài.
4. **C/D · Mở rộng SQLite cho 40/120 câu.** Kiểm tra chuyển đổi trên bản sao database có bài 20 câu cũ. Lưu đủ từng câu, sửa câu cuối của mỗi mẫu, mở lại và xuất đúng điểm.
5. **B/C · Kiểm chứng trên giấy và đo tốc độ.** Khi có phiếu thật kèm nhãn, đo tỷ lệ đọc đúng, số bài lệch điểm và thời gian mỗi phiếu theo từng mẫu. Theo dõi riêng lỗi ảnh tham chiếu đã ghi nhận. Tổng hợp bằng chứng web và giấy thật cho C14.

> **Cập nhật 27/11/2026:** Người dùng đã cung cấp source A:
> https://github.com/nguyenbaoloc05/omr-web-app (main).
> Đã clone vào `archive/external/member_a_20261127/`, commit
> `8d2d4cf87f614b02fea3bc30d55b11a3a640ed5b`, và đọc các trang UI.
> Xem `docs/member_a_review.md`. A có upload/key session nhưng results còn giả lập
> A cho cả 20 câu; chưa nối B/C/D. Những ghi chú “chưa có source/link A” bên dưới
> là lịch sử và đã được thay thế; tích hợp C05 vẫn chưa hoàn thành.

**Workspace:** `D:\OMR_grading_system`  
**Ngày rà soát:** 25/11/2026  
**Ngôn ngữ trao đổi:** Tiếng Việt; code Python dùng tên hàm/biến tiếng Anh.  
**Mục đích:** Tài liệu này là điểm bắt đầu khi chuyển cuộc trao đổi sang một GPT Plus mới. Nó tóm tắt project thực tế, quyết định đã chốt, phần đã làm, bằng chứng, giới hạn và các bước còn lại.  
**Quan hệ với tài liệu khác:** Tài liệu này cập nhật và tóm tắt trạng thái mới hơn. `OMR_CODEX_HANDOFF.md` là bản bàn giao lịch sử chi tiết, nhưng nhiều đoạn trong đó ghi trạng thái trước khi C05/C07–C13 được thực hiện; luôn ưu tiên trạng thái và cảnh báo trong file này.

## Bắt đầu nhanh cho GPT mới

Đọc theo thứ tự:

1. `docs/HANDOFF_GPTPLUS.md` (file này).
2. `README.md` và `outputs/README.md`.
3. `docs/omr_contract.md`, `docs/integration.md`, `docs/database_integration.md`.
4. Khi làm về thuật toán/đánh giá: `docs/omr_algorithm.md`, `docs/omr_flowcharts.md`, `docs/c13_presentation_notes.md`, rồi các báo cáo trong `reports/`.
5. Kiểm tra cây workspace thật. Workspace **không có Git repository**; không giả định có branch hay diff.

Đừng gọi 97,5% là độ chính xác trên giấy thi thật. Đó là kết quả synthetic. Đừng tuyên bố Holdout hoàn toàn blind: batch cũ trước C11 đã xử lý `split=all`, bao gồm Holdout. Không tự đổi template B, source D, chính sách điểm, cấu hình khóa, nhãn hoặc dữ liệu kết quả. Nếu người dùng yêu cầu thay đổi thì làm trong phạm vi họ cho phép, ghi lại bằng chứng và phân biệt test code với đánh giá recognition.

## 1. Tổng quan sản phẩm

Đây là project Python dùng OpenCV/NumPy để đọc phiếu trắc nghiệm cố định **Form20 v0.2**. Một phiếu có 20 câu; mỗi câu có A/B/C/D; mỗi câu đúng bằng 0,5 điểm trên thang 10. Phân công dự kiến: B xử lý ảnh và template, C đọc/chấm/review/visualization, D cung cấp SQLite/repository, A làm giao diện và điều phối.

Luồng hiện có ở mức module/demo:

```text
Ảnh phiếu
  → B: phát hiện khung, căn chỉnh, binary
  → C: chuẩn hóa polarity, cắt 80 ROI, tính tỷ lệ tô, phân loại 20 câu
  → C: so với answer key, tính điểm, tạo hình chú thích
  → tùy chọn: review thủ công, tạo dữ liệu effective và chấm lại
  → C→D: lưu bài mới vào SQLite và lưu evidence đầy đủ dạng JSON
```

Các module B/C và adapter lưu bài mới D chạy được độc lập/demo. **Chưa có source giao diện A trong workspace và chưa có tích hợp sản phẩm A–B–C–D hoàn chỉnh.** Tài liệu bàn giao không thay thế việc xác minh app thật.

## 2. Cấu hình và hợp đồng ảnh hiện hành

`configs/omr.json` hiện có version `0.4-c08-locked`:

```json
{
  "recognition": {
    "blank_threshold": 0.08,
    "fill_threshold": 0.30,
    "min_margin": 0.15
  },
  "grading": {
    "max_score": 10.0,
    "blank_score": 0,
    "multiple_score": 0,
    "review_uncertain": false
  },
  "preprocessing": {
    "method": "otsu",
    "block_size": 91,
    "c_value": 9.0
  }
}
```

Các ngưỡng trên được chọn trên Development synthetic; chúng chưa được hiệu chuẩn bằng giấy thi thật. Không chỉnh threshold dựa trên C11 rồi tiếp tục gọi cùng Holdout là blind. Nếu phát triển từ lỗi C11 thì cần một tập đánh giá độc lập mới.

`configs/sheet_template.json` là template B `Form20_EN_6SBD_AD` v0.2. Ảnh aligned phải rộng 1200, cao 1700, uint8; grayscale shape `(1700,1200)` hoặc BGR `(1700,1200,3)`. Template định nghĩa 20 câu và 80 ô; các ROI là hình vuông 17×17 px bên trong bubble. Tọa độ bắt đầu ở góc trên trái; cắt bằng `image[y:y+h, x:x+w]`.

B `process_sheet(image)` trả `(aligned, binary)`, binary có giấy=255, mực=0. C adapter nhận các mode `bgr`, `gray`, `binary`, `binary_inv` và chuẩn hóa sang giấy=0, mực=255. C không tự resize, căn chỉnh, đoán chiều hay tự xác minh ảnh thuộc template nào.

**Giới hạn hướng phiếu:** B không trả orientation verdict hoặc metadata template. `recognize_aligned_sheet` kiểm tra cờ `alignment_ok=True` do caller truyền, ID/version và cấu trúc/dimensions; nó không chứng minh cờ đó là đúng. Phiếu lật 180° có thể vẫn đủ kích thước nhưng ROI không khớp. Caller A/B phải có bước xác minh hướng/template/đúng submission trước khi xác nhận.

## 3. Thuật toán nhận dạng và chấm

### Pipeline B

Trong `core/image_pipeline.py` và `core/sheet_detection.py`:

1. Chuyển ảnh sang grayscale; làm mờ Gaussian 3×3.
2. Canny với ngưỡng 50/150.
3. Tìm contour ngoài diện tích lớn, xấp xỉ đa giác bằng epsilon `0.02 * perimeter`, chọn tứ giác lồi đạt điều kiện diện tích.
4. Sắp góc TL/TR/BR/BL, warp phối cảnh về 1200×1700.
5. Làm mờ Gaussian và threshold Otsu tạo binary, giấy trắng/mực đen.

Pipeline có thể báo lỗi nếu không tìm thấy trang có bốn góc. Cần dừng xử lý khi alignment fail; không fallback chấm ảnh chưa căn chỉnh.

### Pipeline C

`core/input_adapter.py` xác thực ảnh/mode/kích thước và chuyển polarity. `core/answer_detection.py` xác thực template rồi đọc 4 ROI trên mỗi câu. Với mỗi lựa chọn:

```text
fill_ratio = số pixel khác 0 trong ROI / diện tích ROI
            = số pixel mực / 289
```

Classifier xét theo thứ tự:

1. Có ít nhất 2 ô `ratio >= 0.30` → `MULTIPLE`.
2. Cả bốn ô `< 0.08` → `BLANK`.
3. Không có ô tô rõ nhưng có dấu ở/vượt 0.08 → `UNCERTAIN`.
4. Có đúng 1 ô tô rõ nhưng ô phụ có `ratio >= 0.08` → `UNCERTAIN`.
5. Kiểm tra margin giữa 2 tỷ lệ cao nhất; dưới 0.15 → `UNCERTAIN`.
6. Các trường hợp còn lại → `VALID` và trả lựa chọn.

Threshold equality thuộc vùng cao hơn. `margin` là chênh lệch tỷ lệ, **không phải xác suất**. `marked_choices` chứa các ô đạt threshold 0.30, không phải mọi dấu vết có thể nhìn thấy. Record recognition gồm `question`, `answer`, `status`, `fill_ratios`, `marked_choices`, `margin`, `needs_review`.

### Chấm điểm C06

`core/grading.py:grade_answers()` kiểm tra template, đủ 20 record và answer key đầy đủ A–D. Chỉ `VALID` khớp key là `CORRECT`; mọi kết quả còn lại (`VALID` sai, `BLANK`, `MULTIPLE`, `UNCERTAIN`) là `WRONG`, 0 điểm.

```text
điểm mỗi câu đúng = 10 / 20 = 0.5
final_score = correct / 20 * 10
correct + wrong = 20
```

`blank`, `multiple`, `uncertain` là thống kê con của `wrong`, không cộng lại. `final_score` có ngay và bằng `provisional_score`; `needs_review` chỉ là gợi ý, không chặn hiển thị/lưu. Recognition vẫn giữ 4 trạng thái; `items[].result` chỉ có CORRECT/WRONG.

**Answer key:** recognition không cần key. Chấm điểm cần key cho đúng đề. `configs/answer_key.json` chỉ là demo key, không phải đáp án thật. Key có thể truyền vào dưới dạng mapping hoặc JSON; cần đủ số câu, đúng A–D. Trong C05 hiện tại chưa đọc key từ bảng `exam_keys` của D; UI/caller phải chọn và truyền key/version đúng.

## 4. Manual review, visualization, lưu DB

### Review C09

Trong `core/review.py`, correction yêu cầu `reason` không rỗng; quyết định cuối là VALID với A–D, hoặc BLANK/MULTIPLE với answer null. Không tự động sửa UNCERTAIN. `apply_corrections()` giữ raw bất biến, trả effective records và audit. Ratios/margin/marked_choices trong effective vẫn là bằng chứng máy. `review_and_regrade()` chấm lại theo cùng key/config. `crop_question_row()` tạo crop ảnh aligned thật chứa cả bốn ô.

Review logic có code và unit tests, nhưng chưa có UI A thu nhận correction và chưa có persistence/history trong SQLite D. Adapter C05 chỉ chấp nhận raw machine records, không nhận effective/reviewed submission.

### Visualization C10

`utils/visualization.py:draw_graded_sheet()` trả bản sao BGR có dấu đúng xanh, sai đỏ, R cho câu reviewed và bảng điểm thêm 190 px; kích thước Form20 thường 1200×1890. Đáp án key nét đứt chỉ được vẽ theo điều kiện đã định. Ảnh overlay là output hiển thị, không dùng lại để nhận dạng.

### C05 lưu bài mới C→D

`core/db_adapter.py` có `build_submission()` và `save_new_submission()`. Lưu vào D qua `database.repository.OMRRepository`, các file D được chép nguyên từ ZIP nguồn. Người dùng đã chốt:

- SQLite lưu `max(A,B,C,D)` làm `fill_ratio`; JSON giữ đủ 4 ratios và raw evidence.
- Giai đoạn đầu chỉ lưu bài mới; review update/history làm phần riêng.
- Demo answer key dùng cho smoke test, không dùng làm key bài thật.

Metadata bắt buộc: `submission_id`, `exam_code`, `source_image`, `template_id`, `template_version`, `key_version`; `student_code` tùy chọn. Cần caller cung cấp ID/version thật và cờ alignment đã xác minh. Adapter kiểm tra lại grade từ key/config, kiểm tra machine recognition tái tạo từ ratios, từ chối payload không nhất quán và ID đã tồn tại. Chỉ Form20 20 câu, thang 10.

JSON archive được ghi trước SQLite, gồm metadata, template/config, key, raw recognitions, grade và payload DB. Hai nơi không chung transaction: DB fail có thể để lại JSON attempt evidence; sự tồn tại của JSON không chứng minh DB commit. Nếu lỗi sau commit nhưng trước readback, tra `submission_id` trong SQLite trước khi retry. API D `get_by_id()` không trả lại template/key version dù các cột đó nằm trong DB.

Không dùng DB default path của D (hard-code `F:\VS saves\Project_ImageProcessing`). Khi tích hợp phải truyền DB path rõ ràng và dùng DB tạm cho test. D `init_db()` hiện tạo 3 bảng; file `database/schema` có thêm `edit_history` nhưng bảng đó không được tạo bởi `init_db()`. Không sửa D/schema hoặc dùng history cho tới khi có contract/migration được duyệt.

## 5. Thành phần và cây thư mục

```text
D:\OMR_grading_system\
├── README.md                         # Hướng dẫn tổng quan và link tài liệu
├── docs/HANDOFF_GPTPLUS.md                # File bàn giao mới nhất
├── OMR_CODEX_HANDOFF.md              # Handoff lịch sử, có ghi chú cũ
├── scripts/demo_omr.py                       # CLI pipeline C, output demo có tên cố định
├── scripts/demo_b05.py                       # Smoke demo pipeline B
├── requirements.txt                  # opencv-python, numpy
├── requirements-dev.txt              # requirements + Pillow>=10.1, pytest
├── configs/
│   ├── sheet_template.json           # Form20 v0.2, geometry B
│   ├── omr.json                      # 0.4-c08-locked
│   ├── answer_key.json               # demo only
│   └── corrections_demo.json         # correction giả lập only
├── core/
│   ├── image_pipeline.py, sheet_detection.py, preprocessing.py  # B
│   ├── validation.py, errors.py, integration.py                 # validation/strict API
│   ├── input_adapter.py                                        # mode/polarity
│   ├── answer_detection.py                                     # ROI/fill/classify
│   ├── grading.py                                              # answer key/score
│   ├── review.py                                               # manual review functions
│   └── db_adapter.py                                           # C→D save-new adapter
├── database/                         # source D: db.py, repository.py, schema
├── utils/                            # debug_overlay.py, visualization.py
├── scripts/
│   ├── batch_test.py                 # smoke batch; output timestamped
│   ├── generate_test_data.py         # tạo synthetic, có thể ghi lại dataset files
│   ├── evaluate_omr.py               # C07/dev evaluator, ghi đè root reports
│   ├── tune_thresholds.py            # C08 trên archived ratios, output không overwrite
│   ├── evaluate_holdout.py           # C11, output dir chỉ tạo một lần
│   ├── demo_database.py              # B→C→D round trip SQLite tạm
│   ├── demo_high_scores.py           # ca điểm cao known-score synthetic
│   └── demo_visualization.py         # ảnh mixed giả lập
├── tests/                            # unit, integration-contract, synthetic, score demo
├── dataset/
│   ├── manifest.csv, ground_truth.csv
│   ├── development/{aligned,raw}/    # 10 ca, cặp aligned/raw
│   └── holdout/{aligned,raw}/        # 10 ca, cặp aligned/raw
├── samples/phieu_nghieng.png         # ảnh mẫu B
├── output_b05/{aligned.png,binary.png} # fixture tham chiếu dùng bởi test/script
├── output_b06/                       # overlay vị trí ROI
├── outputs/                          # kết quả demo/batch/known-score
│   ├── README.md
│   ├── batch_tests/synthetic/20261121_000630_147792/  # cũ, có split=all
│   └── high_score_tests/20261123_130844_802306/       # 6 ca × 2 mode
├── reports/
│   ├── c07_baseline_20261122/        # baseline nguyên gốc + config/provenance
│   ├── c08_development/              # grid, proposal, verified Development output
│   ├── c11_holdout/                  # locked run, raw/aligned CSV, summaries, hashes
│   └── workspace_status_20261122.md  # investigation notes
├── docs/                             # contract, C12, C13, integration, review, output
├── archive/external/                 # ZIP nguồn D và dataset D 247 ảnh
├── archive/backups/                  # snapshots trước khi sửa
└── .venv/                            # local environment; ignored/không phải source bàn giao
```

`output_b05` trông như output tạm nhưng thực tế là fixture được tests/scripts dùng. Không xóa. Chi tiết ý nghĩa JSON/CSV/ảnh nằm trong `outputs/README.md`.

## 6. Task C01–C14: trạng thái có bằng chứng

`[x]` có triển khai/bằng chứng trong phạm vi nêu; `[~]` làm được một phần nhưng còn nghiệm thu/tích hợp; `[ ]` chưa làm. Các trạng thái không tự động đồng nghĩa Leader/nhóm đã nghiệm thu.

| Task | Trạng thái | Bằng chứng và phần còn lại |
|---|---|---|
| C01 — Thiết kế thuật toán/API | `[~]` | `docs/omr_contract.md`, `docs/integration.md` có contract/API. Nghiệm thu chính thức với A/B/D chưa xác nhận. |
| C02 — Xác định ROI | `[x]` | 80 ROI 17×17 từ Form20 v0.2; template validation và tests. |
| C03 — Fill Ratio | `[~]` | Đếm pixel/289 và unit tests đã có. Chưa hiệu chuẩn với giấy/nét bút thật. |
| C04 — Bốn trạng thái | `[x]` | VALID/BLANK/MULTIPLE/UNCERTAIN classifier, boundary validation và tests. |
| C05 — Tích hợp B→C→A/D | `[~]` | Strict B→C entry point; C→D save-new adapter, JSON/SQLite roundtrip trên DB tạm. A source/UI chưa có; chưa có end-to-end sản phẩm, review persistence chưa nối. |
| C06 — Automatic grading | `[x]` | CORRECT/WRONG, key validation, thang điểm, consistency tests. Chính sách đã chốt. |
| C07 — Baseline có nhãn | `[x]` | 10 ca Development synthetic, 200 nhãn, `intent`; raw/aligned riêng, baseline đã lưu. Không phải giấy thật. |
| C08 — Tune threshold | `[x]` | Thử 240 cấu hình từ archived Development ratios; chọn blank=.08, kiểm chứng lại từ ảnh, khóa `0.4-c08-locked`. |
| C09 — Manual Review | `[~]` | Validate/apply/regrade/crop và tests; chưa có UI A, SQLite audit/history. |
| C10 — Visualization | `[x]` | Overlay, grading marks, reviewed marker, docs/demo/tests. |
| C11 — Holdout | `[~]` | Đã chạy 10 synthetic cases, raw/aligned 195/200 mỗi mode và lưu hash. Nhưng batch cũ trước đó đã xử lý Holdout; không thể chứng nhận đây là blind test. Không có giấy thật. |
| C12 — Algorithm document | `[x]` | `docs/omr_algorithm.md`, đối chiếu code/cấu hình/báo cáo. Chưa có nghiệm thu nhóm. |
| C13 — Flowchart/presentation | `[~]` | `docs/omr_flowcharts.md` có 4 Mermaid; `docs/c13_presentation_notes.md` có slide notes và bảng. Chưa tạo PowerPoint hoặc được nhóm duyệt. |
| C14 — Final test/report | `[ ]` | Chưa làm end-to-end A+B+C+D, chưa có real-paper evaluation, chưa tạo báo cáo final grading thật. |

Task khác đã làm trong phiên làm việc:

- `[x]` C05 decision: max ratio SQLite + full ratios JSON, save new first, demo key cho smoke tests.
- `[x]` C08 proposal applied after user approval; C11 executed once.
- `[x]` Folder cleanup: xóa cache/temp và file rỗng, gom ZIP/backups, tạo `README.md` và `outputs/README.md`.
- `[x]` Known-score synthetic set: 8, 8.5, 9, 9.5, 10 và mixed 8.0; aligned/raw đều pass.
- `[x]` New handoff task: file này; handoff cũ giữ lại để tra lịch sử.

## 7. Đánh giá và mức độ tin cậy

### C07 baseline và C08

Policy được dùng là **intent**. 10 Development sheets, tổng 200 nhãn cho mỗi mode. Exact match yêu cầu cả status và answer chính xác; lỗi pipeline tính đủ 20 câu là mismatch.

| Giai đoạn | Config | Raw | Aligned |
|---|---|---:|---:|
| C07 Development baseline | blank .10, fill .30, margin .15 | 195/200 = 97,5% | 195/200 = 97,5% |
| C08 Development candidate | blank .08, fill .30, margin .15 | 196/200 = 98% | 195/200 = 97,5% |

Một câu mơ hồ raw đổi từ VALID sai thành UNCERTAIN đúng. Ba dấu tô nhạt ở Development cho ratios A–D đều bằng 0 sau preprocessing; chỉ thay classifier thresholds không khôi phục được dấu đã mất. Xem `reports/c08_development/report.md`.

### C11 Holdout run

Với config khóa `0.4-c08-locked`, 10 Holdout synthetic và 200 nhãn mỗi mode:

| Metric | Raw | Aligned |
|---|---:|---:|
| Exact match | 195/200 (97,5%) | 195/200 (97,5%) |
| Phiếu pipeline fail | 0 | 0 |
| Dự đoán VALID sai nhãn | 0 | 0 |
| UNCERTAIN dự đoán | 12 (6%) | 11 (5,5%) |
| Expected VALID bị từ chối thành BLANK/UNCERTAIN | 5 | 5 |

**Provenance caveat:** `outputs/batch_tests/synthetic/20261121_000630_147792/run_config.json` xác nhận batch cũ chạy `split=all`; `summary.csv` có hol_01..hol_10 thành công. Tức Holdout đã được xử lý trước C11. Không rõ người dùng đã xem/dùng các kết quả ấy để tune hay chưa. C11 vẫn là phép đo config khóa đã ghi lại, nhưng mức blind độc lập không thể chứng nhận. Nếu C11 errors ảnh hưởng threshold decisions trong tương lai, cần tập mới.

Development/Holdout synthetic dùng cùng template/nền/cách sinh, khác seed. Raw/aligned là hai dạng của cùng ca, không tính thành 400 bài độc lập. Các tỷ lệ này **không dự đoán accuracy trên giấy thật**.

### High-score known-answer examples

`scripts/demo_high_scores.py` tạo 6 ca known-score; mỗi ca chạy aligned và raw phối cảnh: scores 8, 8.5, 9, 9.5, 10, cùng ca 8 có 16 correct + 1 wrong + blank + multiple + uncertain. Kết quả gần nhất ở `outputs/high_score_tests/20261123_130844_802306/summary.csv`: **12/12 run khớp score/recognition mong đợi**. `tests/test_high_scores.py` chạy riêng: **12 passed**.

Các ca được vẽ có chủ ý theo demo key; hữu ích để kiểm tra đường đi nhận dạng/chấm và điểm cao, **không phải đánh giá độc lập độ chính xác**. Batch C07 cũ có điểm thấp vì đáp án được chọn ngẫu nhiên độc lập với key; điểm thấp tự nó không chứng minh nhận dạng kém.

### Test suite

- Full suite gần nhất được chạy trước khi thêm high-score tests: **231 passed, 1 failed**.
- Failure lặp lại là `tests/test_answer_detection.py::test_b_pipeline`: binary từ pipeline hiện khác `output_b05/binary.png` tại 226 pixels / 2,040,000. Ảnh aligned tái tạo lệch 67,813 pixel với max grayscale difference 6; tiền xử lý ảnh aligned reference thì tạo binary khớp reference. Với mẫu này 226 pixel lệch nằm ngoài 80 ROI. Nguyên nhân gốc chưa xác định; không nới assertion, sửa B hay thay reference.
- Sau mốc full suite, `tests/test_high_scores.py` được thêm và chạy riêng **12 passed**. **Chưa có full-suite run sau thêm test đó/cleanup**, nên không báo tổng pass/fail hiện hành theo phép cộng suy đoán.
- Các bằng chứng trước đó: 11 adapter tests passed; demo B→C→D save/readback 20 câu thành công trên SQLite tạm.

Unit-test pass, synthetic smoke, high-score known cases, accuracy trên synthetic Development, Holdout metrics và real-paper validation là các loại bằng chứng khác nhau. Không gộp chúng thành một số “độ chính xác tổng thể”.

## 8. Real paper và Member A

Chưa có ảnh Form20 đã tô kèm ground truth trong workspace. Người dùng muốn thử giấy thật; do Member B đang kẹt/chưa cung cấp phiếu, đã đồng ý làm C12/C13 trước và quay lại thử thực tế sau. Đây vẫn là việc mở, không phải bị hủy.

Đã tìm một số nguồn công khai trước đó:

- [Tamaulipas MCQ OMR dataset — Mendeley Data](https://data.mendeley.com/datasets/djmynjwjpy/2): mô tả 5.721 phiếu scan, 90 hoặc 100 câu, 4 lựa chọn và nhãn người quan sát. Khác template Form20; chỉ dùng nếu tạo pipeline/template riêng.
- [Dataset 145 phiếu, 30 câu — GitHub](https://github.com/Fardin-Mahmud/Automated-OMR-Sheet-Evaluation-and-Grading-System): mô tả repo nói có ảnh scan và ground-truth CSV; cần kiểm tra nội dung/license trước khi dùng.
- OMRChecker samples là mẫu tham khảo cấu hình, không mặc nhiên là tập ground truth phù hợp: <https://github.com/Udayraj123/OMRChecker/tree/master/samples>.

`archive/external/dataset_OMR.zip` là 247 ảnh D khác Form20; chưa có ánh xạ tin cậy ảnh↔ground truth. Không dùng để báo Form20 accuracy. Bản PDF in Form20 v0.2 chưa thấy trong source root hiện tại. Không có URL/repository source A được cung cấp.

Để thử Form20 thực tế: cần ảnh scan/chụp phiếu đã tô, đúng template v0.2, answer key tương ứng, và ground truth độc lập cho từng câu (đánh dấu VALID/BLANK/MULTIPLE/UNCERTAIN và đáp án khi VALID). Chia dữ liệu theo phiếu/nhóm nguồn, không chia ảnh biến thể cùng một phiếu qua train/test. Đo riêng alignment fail, recognition status+answer, grading correctness, uncertain rate và thời gian mỗi phiếu. Không lấy answer key làm ground truth phần nhận dạng.

## 9. Cấu trúc output và hành vi ghi file

`outputs/README.md` giải thích chi tiết. Tóm lược:

- `outputs/recognition/results.json`, `grading/results.json`, `review/results.json`, `graded_images/*`: demo CLI ghi tên cố định và có thể overwrite; output không được ghi ở lần mới có thể còn từ lần trước.
- `outputs/batch_tests/<source>/<timestamp>/`: mỗi lần batch tạo folder mới với run_config, summary và folder mỗi phiếu. `state=OK` chỉ có nghĩa pipeline kết thúc; không có nghĩa đúng ground truth.
- `outputs/high_score_tests/<timestamp>/`: known-score test cases và input/recognition/grading/overlay.
- `output_b05/`: fixture B quan trọng, được nhiều tests/scripts dùng.
- `reports/c07_baseline_20261122/`: baseline Development nguyên gốc; `reports/c08_development/`: tuning; `reports/c11_holdout/`: locked run/provenance.

Evaluator `scripts/evaluate_omr.py` ghi đè root `reports/recognition_v1*.csv/json`. Baseline archive giữ bản copy. `scripts.tune_thresholds` và `scripts.evaluate_holdout` tạo output folder với `exist_ok=False`, nên không tự rerun trong cùng workspace. `scripts.generate_test_data` có thể ghi đè synthetic files. `batch_test --split all` xử lý Holdout; không chạy chỉ để xem output.

## 10. Chạy các lệnh chính

Chạy PowerShell từ project root `D:\OMR_grading_system`. `.venv` có sẵn trong workspace nhưng không được đưa vào source archive; requirements chưa pin phiên bản.

```powershell
# nhận dạng ảnh B sample
.\.venv\Scripts\python.exe scripts/demo_omr.py

# chấm bằng demo key và vẽ overlay (demo key only)
.\.venv\Scripts\python.exe scripts/demo_omr.py --answer-key configs/answer_key.json --visualize

# demo lưu B→C→D bằng SQLite/JSON tạm
.\.venv\Scripts\python.exe -m scripts.demo_database

# sinh known-score runs mới (ghi folder timestamp mới)
.\.venv\Scripts\python.exe -m scripts.demo_high_scores

# test riêng bộ known-score
.\.venv\Scripts\python.exe -m pytest tests/test_high_scores.py -q

# full suite: cần chạy lại ở đầu một lượt review code mới để cập nhật baseline
.\.venv\Scripts\python.exe -m pytest tests -q
```

Trên môi trường bàn giao đã thấy Python 3.11.0, OpenCV 5.1.0, NumPy 2.4.6 ở báo cáo C11; môi trường hiện tại có thể khác. Kiểm tra requirements và output thực tế trước khi cài package. Không chạy lại Holdout/evaluator/generator một cách vô thức.

## 11. Rủi ro và việc chưa làm

1. **UI A và orchestration:** chưa có code; cần source/link hoặc checkout A. Xác minh chọn file, mã đề, answer key/version, IDs, ảnh đúng submission, xử lý errors, output isolation.
2. **Orientation/template verification:** cần B/A chốt cách xác thực; không set `alignment_ok=True` mù quáng.
3. **Real-paper evaluation:** cần phiếu đúng Form20 và ground truth; đặc biệt đánh giá dấu tô nhạt, tẩy/xóa, nhiều lựa chọn, ánh sáng, ảnh nghiêng và giấy khác nhau.
4. **C05 transaction boundary:** JSON/SQLite là hai hệ thống ghi riêng; quyết định retry/reconciliation cần rõ.
5. **Manual Review persistence:** hiện file/module thôi; chưa update SQLite, không có history/reason persistence đã nghiệm thu. D schema chỉ một phần support.
6. **B fixture mismatch:** một test binary exact equality fail. Chưa biết khác biệt do source/environment/reference generation. 226 binary pixels ngoài ROI trên sample hiện tại không chứng minh an toàn cho mọi ảnh.
7. **Dataset D:** 247 ảnh không matching Form20 và thiếu trusted labels.
8. **Git/source management:** không có `.git` ở workspace; backups có trong archive. Thiết lập Git/branch có thể là việc riêng trước các thay đổi lớn, nhưng không được giả định đã commit gì.
9. **C14:** chưa có full-system acceptance, chưa có final grading report trên dữ liệu thật.

## 12. Lộ trình được đề xuất

1. Nếu bắt đầu code review: chạy full suite để có baseline mới (sẽ có thêm 12 high-score cases so với mốc lịch sử); ghi nguyên trạng lỗi B.
2. Rà source C/D adapter theo failure/transaction/metadata, nhưng không sửa B/D/schema/config khóa nếu chưa có yêu cầu rõ.
3. Thu thập phiếu thật đúng Form20; trước tiên xác nhận hướng/template, rồi đo recognition/grade/per-sheet speed. Nếu dùng nguồn phiếu khác, tách task template/pipeline khác.
4. Có source A thì tích hợp luồng UI và chạy DB tạm end-to-end; không dùng demo key cho đề thật.
5. Chỉ sau khi có mapping review persistence và evidence thật mới hoàn tất C14.

## 13. Prompt có thể gửi cho GPT Plus mới

```text
Tiếp tục project OMR trong D:\OMR_grading_system. Trước tiên đọc docs/HANDOFF_GPTPLUS.md,
README.md, docs/omr_contract.md, docs/integration.md, docs/database_integration.md,
và kiểm tra workspace thật. Workspace hiện chưa có Git repo; đừng giả định source
Member A có sẵn. Trao đổi tiếng Việt, code Python gọn.

Form hiện tại Form20 v0.2, 20 câu A–D, config 0.4-c08-locked
(blank=.08, fill=.30, margin=.15), scoring CORRECT/WRONG trên thang 10.
Giữ source B/D, template/schema/grading và config khóa nếu chưa được yêu cầu đổi.
Answer key trong configs là DEMO. Không gọi synthetic metrics là real-paper accuracy.

Trạng thái: C01–C14 có bảng checkbox trong handoff. C05 có adapter save-new C→D,
chưa có UI A hoặc review history. C12/C13 đã có tài liệu. High-score synthetic
12 trường hợp pass riêng. Full suite lịch sử gần nhất trước high-score tests là
231 passed, 1 B reference equality fail; chưa rerun toàn suite sau additions.

Lưu ý provenance: batch outputs/batch_tests/synthetic/20261121_000630_147792 đã
chạy split=all, gồm Holdout trước C11. Không tuyên bố C11 là blind tuyệt đối;
chưa rõ batch cũ có được dùng để tune hay không. Không chạy Holdout thêm nếu không
có mục đích và kế hoạch độc lập mới. C11 metrics là synthetic.

Việc tiếp theo cần theo yêu cầu hiện tại của người dùng; ưu tiên xác minh dữ liệu
thật Form20, tích hợp source A khi được cung cấp, và rà lỗi/độ bền C→D. Mỗi báo cáo
phân biệt unit tests, smoke tests, synthetic evaluation và real-paper evaluation.
```

## 14. Tài liệu tra cứu

- `README.md` — cách chạy và cấu trúc project.
- `outputs/README.md` — JSON, CSV, overlays, batch/high-score output.
- `docs/omr_contract.md` — contract C/API chi tiết; chú ý phần threshold trong một số mô tả lịch sử có thể ghi baseline .10, còn config khóa hiện tại là .08.
- `docs/omr_algorithm.md` — mô tả thuật toán hiện tại.
- `docs/omr_flowcharts.md`, `docs/c13_presentation_notes.md` — flowcharts và nội dung thuyết trình.
- `docs/database_integration.md` — adapter C→D, fields, errors và giới hạn.
- `docs/manual_review.md`, `docs/visualization.md`, `docs/input_adapter.md` — C09/C10/adapter.
- `reports/c07_baseline_20261122/`, `reports/c08_development/`, `reports/c11_holdout/` — bằng chứng kết quả và provenance.
- `OMR_CODEX_HANDOFF.md` — bản bàn giao cũ, hữu ích cho lịch sử nhưng có trạng thái lỗi thời ở phần thân.

