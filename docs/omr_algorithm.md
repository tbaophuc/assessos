# C12 — Thuật toán nhận dạng và chấm điểm OMR

Ngày cập nhật: 22/11/2026. Phạm vi: code hiện có của B/C, adapter lưu bài mới
vào D và kết quả synthetic đã chạy. Cấu hình hiện hành: `0.4-c08-locked`.
Tài liệu mô tả triển khai, chưa phải biên bản nghiệm thu toàn bộ ứng dụng.

Đính chính sau rà thư mục: batch `20261121_000630_147792` trong outputs đã
chạy split=all, gồm Holdout trước C11. Chưa biết kết quả này từng được dùng
để tuning hay chưa; không xác nhận Holdout chưa từng được xử lý/xem. Số liệu
C11 không đổi, nhưng cần tập độc lập mới nếu yêu cầu đánh giá mù chắc chắn.

## 1. Bài toán và phân công

Đầu vào là ảnh phiếu Form20 v0.2 gồm 20 câu, mỗi câu bốn lựa chọn A/B/C/D,
cùng đáp án đúng và thông tin bài thi. Đầu ra gồm kết quả nhận dạng từng câu,
điểm thang 10, ảnh đánh dấu và dữ liệu lưu trữ. Phương pháp dùng OpenCV/NumPy,
ROI cố định và tỷ lệ pixel mực; không huấn luyện mô hình học máy.

| Thành viên | Trách nhiệm | Trạng thái hiện tại |
|---|---|---|
| B | Phát hiện khung, căn chỉnh, tạo ảnh binary và template | Có pipeline; chưa xác minh hướng/template tự động |
| C | Adapter ảnh, ROI, fill ratio, phân loại, chấm, review, hiển thị | Đã triển khai và kiểm thử |
| D | SQLite, repository, export | Adapter C đã lưu/đọc bài mới; chưa nối lịch sử review |
| A | Giao diện và điều phối toàn bộ luồng | Chưa có source trong workspace để tích hợp |

## 2. Căn chỉnh và hợp đồng đầu vào

`core/image_pipeline.py:process_sheet` chuyển grayscale, làm mờ Gaussian 3×3,
tìm biên Canny với ngưỡng 50/150, rồi tìm contour ngoài có diện tích lớn.
`tim_khung_phieu` xét contour theo diện tích giảm dần, yêu cầu diện tích ít nhất
1/4 ảnh biên, xấp xỉ đa giác với epsilon bằng 0,02 chu vi và chọn tứ giác lồi.
`align_sheet` sắp góc TL/TR/BR/BL và biến đổi phối cảnh về 1200×1700 pixel.
Ảnh aligned được làm mờ Gaussian rồi phân ngưỡng Otsu thành binary.

B trả `(aligned, binary)`, với giấy=255, mực=0. B không trả metadata hoặc
kết luận hướng phiếu. Kích thước đúng không chứng minh ảnh đúng mẫu hoặc đúng
chiều; phiếu xoay 180° có thể vẫn qua điều kiện kích thước.

Strict entry point `recognize_aligned_sheet` yêu cầu `alignment_ok=True`,
template ID/version đúng và ảnh hợp lệ. Đây là kiểm tra thông tin caller cung cấp,
không phải bộ nhận diện hướng/template từ pixel. A/B phải xác minh các điều kiện
này và bảo đảm ảnh aligned/binary thuộc cùng bài trước khi gọi.

`prepare_omr_input` nhận `bgr`, `gray`, `binary`, `binary_inv`. Với binary B,
adapter đảo bằng `cv2.bitwise_not` để quy về mực=255, giấy=0. BGR/gray có thể
được phân ngưỡng Otsu hoặc adaptive Gaussian theo cấu hình. Nhánh B→C hiện dùng
binary B nên không phân ngưỡng lần nữa; block_size/c_value không tác động nhánh này.
Adapter không tự resize, đoán polarity hay căn chỉnh lại ảnh.

## 3. ROI và fill ratio

Template `Form20_EN_6SBD_AD`, version `0.2`, định nghĩa hai cột: câu 1–10 và
11–20. Mỗi câu có bốn ROI vuông bên trong bubble, tổng 80 ROI. Mỗi ROI 17×17,
diện tích 289 pixel. Gốc tọa độ ở góc trên trái, cắt ảnh bằng `[y:y+h, x:x+w]`.
Ví dụ câu 1 A: tâm (430,1058), ROI (422,1050,17,17).

Với câu q, lựa chọn c, tỷ lệ tô được tính:

```text
r(q,c) = countNonZero(binary_inv[y:y+h, x:x+w]) / (w*h)
       = số pixel mực / 289
0 ≤ r(q,c) ≤ 1
```

Ảnh phải là uint8 nhị phân đúng 0/255. Template phải đủ câu/lựa chọn, ROI có
kích thước và tâm đúng, không ra ngoài ảnh hoặc chồng nhau. Không dùng mask tròn
bổ sung; tham số legacy inner_mask_ratio hợp lệ được chấp nhận nhưng bỏ qua.

## 4. Phân loại bảo thủ

Ngưỡng đã khóa: blank_threshold L=0,08; fill_threshold H=0,30; min_margin M=0,15.
Gọi r1, r2 là hai tỷ lệ lớn nhất và margin=r1−r2. Dấu tô rõ có r≥H;
dấu phụ/mơ hồ có L≤r<H. Áp dụng đúng thứ tự:

| Điều kiện | Trạng thái | Answer |
|---|---|---|
| Ít nhất hai lựa chọn r≥H | MULTIPLE | null |
| Tất cả r<L | BLANK | null |
| Không có lựa chọn r≥H, nhưng có r≥L | UNCERTAIN | null |
| Đúng một lựa chọn r≥H và có lựa chọn phụ r≥L | UNCERTAIN | null |
| Một tô rõ, lựa chọn phụ đều <L, nhưng margin<M | UNCERTAIN | null |
| Các trường hợp còn lại | VALID | Lựa chọn tô rõ |

Bằng ngưỡng được tính vào vùng cao hơn. So sánh margin dùng dung sai tuyệt đối
1e−12. Với bộ ngưỡng hiện tại, sau kiểm tra dấu phụ thì margin>0,22 nên điều kiện
margin<0,15 không còn quyết định kết quả; vẫn giữ để hỗ trợ cấu hình khác.
Margin không phải xác suất tin cậy.

Mỗi record có đúng bảy trường: `question`, `answer`, `status`, `fill_ratios`,
`marked_choices`, `margin`, `needs_review`. marked_choices chỉ gồm các ô đạt H;
needs_review là true khi UNCERTAIN. Hàm nhận dạng không sửa ảnh đầu vào.

## 5. Chấm điểm

`grade_answers` kiểm tra đủ 20 câu và answer key A–D hợp lệ. Một câu chỉ CORRECT
khi trạng thái VALID và answer khớp key. Mọi trường hợp còn lại là WRONG.

```text
points(q) = 0.5 nếu VALID và answer(q) = key(q); ngược lại 0
score = correct / 20 * 10
correct + wrong = 20
```

BLANK/MULTIPLE/UNCERTAIN là các tập con của wrong, không cộng lần thứ hai.
final_score là số ngay sau chấm và bằng provisional_score. needs_review chỉ
gợi ý kiểm tra, không chặn lưu hoặc hiển thị điểm. Các trạng thái nhận dạng được
giữ để giải thích; result chấm điểm chỉ có CORRECT/WRONG. Demo key không đại diện
đáp án của bài thi thật hoặc nhãn nhận dạng.

## 6. Review và hiển thị

Giáo viên có thể sửa bất kỳ câu nào. Correction cần reason không trống;
VALID cần đáp án A–D, BLANK/MULTIPLE cần null; không dùng UNCERTAIN làm quyết
định cuối của người sửa. `apply_corrections` tạo bản sao effective và audit,
giữ nguyên raw. Ratios, margin, marked_choices trong effective vẫn là evidence
của máy; answer/status phản ánh quyết định người sửa. Chấm lại cùng key/version.

`crop_question_row` cắt cả hàng bốn bubble trên ảnh aligned thật để review.
`draw_graded_sheet` vẽ dấu đúng xanh, sai đỏ, ký hiệu R cho câu đã review;
viền đáp án đúng nét đứt chỉ áp dụng VALID nhưng sai. Output là bản sao BGR,
nối bảng điểm cao 190 pixel, tổng 1200×1890; không đưa ngược vào nhận dạng.

## 7. Lưu bài mới C→D

`save_new_submission` yêu cầu metadata thật, cờ xác minh căn chỉnh và raw records.
Adapter kiểm tra lại phân loại từ ratios và điểm từ key/config; từ chối kết quả
không nhất quán, ID trùng và dữ liệu review không thuộc API giai đoạn này.

SQLite lưu max(A,B,C,D) vào fill_ratio, trạng thái, đáp án, is_correct,
score_delta và total_score. JSON riêng giữ đầy đủ bốn ratios, margin, raw,
template, config, key, metadata và payload. JSON được ghi trước DB. Khi DB lỗi,
JSON còn lại có thể chỉ là bằng chứng lần lưu thử; phải truy vấn ID để biết đã
commit hay chưa. Hai nơi lưu không chung transaction. D chưa có API review
update/history được nối vào flow này. Xem `database_integration.md`.

## 8. Kiểm thử, lựa chọn ngưỡng và kết quả

Dataset synthetic gồm 20 ca, chia 10 Development/10 Holdout, mỗi ca có ảnh raw
và aligned. Hai ảnh cùng ca không độc lập. Policy intent đo trạng thái/đáp án
được chủ ý tạo trong dữ liệu. Một exact match yêu cầu cả status và answer khớp.
Phiếu xử lý lỗi vẫn tính 20 câu không khớp, không loại khỏi mẫu số.

| Giai đoạn | Cấu hình | Raw | Aligned |
|---|---|---:|---:|
| C07 Development | blank=.10, fill=.30, margin=.15 | 195/200 (97,5%) | 195/200 (97,5%) |
| C08 Development | blank=.08, fill=.30, margin=.15 | 196/200 (98%) | 195/200 (97,5%) |
| C11 Holdout | 0.4-c08-locked | 195/200 (97,5%) | 195/200 (97,5%) |

C08 xét 240 bộ ngưỡng, không cho giảm exact matches hoặc tăng VALID sai nhãn
ở bất kỳ luồng nào; ưu tiên số khớp raw và các tiêu chí phụ được ghi trong script.
Ứng viên tốt nhất trong grid giảm blank threshold .10→.08, sửa một câu mơ hồ
bị nhận VALID thành UNCERTAIN. Đã kiểm tra lại từ ảnh Development trước khi khóa.

C11 ghi hash cấu hình/code/input trước dự đoán, kiểm tra lại sau chạy; không
chỉnh ngưỡng theo kết quả. Cả hai luồng không fail phiếu, không có VALID sai nhãn.
UNCERTAIN raw 12/200, aligned 11/200. Các lỗi còn lại là expected VALID bị nhận
BLANK/UNCERTAIN. Lịch sử chưa sử dụng Holdout trước phiên này dựa trên handoff;
không có bằng chứng độc lập kiểm tra toàn bộ lịch sử trước bàn giao.

Suite gần nhất: 231 passed, 1 failed cũ. Test fail so binary tái tạo với ảnh
reference khác 226 pixel, không thuộc ROI; khác biệt đã có ở aligned. Chưa xác
định nguyên nhân gốc; không nới assertion hay thay reference. Đây không phải lỗi
tốc độ. C11 đo tổng thời gian một lần khoảng .289 s raw và .125 s aligned cho
10 ảnh, có cả công việc evaluator; không phải benchmark tốc độ từng bài.

## 9. Giới hạn và hướng tiếp tục

- Synthetic cùng nền/mẫu không thay thế giấy thật, nét bút thật và ảnh điện thoại.
- Ba ca Development tô nhạt có mọi ratio bằng 0: classifier không thể khôi phục
  thông tin đã mất trong nhị phân hóa chỉ bằng chỉnh ngưỡng.
- Hướng/template chưa được xác minh tự động; strict wrapper tin caller.
- Chưa tích hợp UI A, chưa lưu lịch sử review và chưa nghiệm thu C14 toàn hệ thống.
- 247 ảnh D khác mẫu và chưa có mapping nhãn đáng tin nên không dùng để báo accuracy.
- Holdout đã được đánh giá; nếu dùng lỗi của nó để phát triển, cần bộ độc lập mới.

Ước lượng riêng bước đếm ROI: O(Q×C×S²), Q=20, C=4, S=17, tức 23.120 pixel
ROI mỗi phiếu; chưa tính kiểm tra ảnh/template, căn chỉnh và tiền xử lý toàn ảnh.
Không suy ra tốc độ thực tế chỉ từ phép đếm này.

## 10. Nguồn bằng chứng trong repository

- Code: core/answer_detection.py, input_adapter.py, integration.py, grading.py,
  review.py, db_adapter.py; utils/visualization.py; pipeline B trong core/.
- C07: `reports/c07_baseline_20261122/` (CSV, config, provenance).
- C08: `reports/c08_development/report.md`, grid.csv, fresh_verification.json.
- C11: `reports/c11_holdout/report.md`, lock.json, CSV và completed.json.
- Hợp đồng chi tiết: `docs/omr_contract.md`; các giá trị .10 trong mô tả development
  lịch sử của contract là baseline cũ; cấu hình hiện hành .08 được ghi ở tài liệu này.
- C13: `docs/omr_flowcharts.md` và `docs/c13_presentation_notes.md`.
