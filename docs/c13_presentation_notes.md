# C13 — Bảng kết quả và nội dung thuyết trình

Đây là nội dung để trình bày cùng flowchart trong `omr_flowcharts.md`, không phải
file PowerPoint. Số liệu lấy từ các báo cáo C07/C08/C11 trong repository.

Đính chính provenance: batch cũ `20261121_000630_147792` đã xử lý cả Holdout
trước C11. Không khẳng định đây là tập chưa từng được xem; chưa có bằng chứng
batch cũ được dùng chọn ngưỡng. Số liệu C11 vẫn giữ nguyên.

## 1. Bài toán và phạm vi

“Nhóm xây dựng hệ thống chấm phiếu Form20 gồm 20 câu A–D. Phần C dùng xử lý ảnh
cổ điển để đo tỷ lệ tô, nhận dạng câu trả lời và chấm điểm. B phụ trách căn chỉnh,
A phụ trách giao diện, D phụ trách lưu trữ.”

Minh họa: flowchart tổng thể. Nêu rõ đã chạy demo B→C→D nhưng chưa nối UI A.

## 2. Cách nhận dạng

“Sau khi B căn chỉnh về 1200×1700, C đảo binary để mực bằng 255. Mỗi đáp án
được đọc qua ROI 17×17; tỷ lệ pixel mực là đặc trưng dùng để phân loại.”

Minh họa: công thức countNonZero/289 và sơ đồ phân loại. Nhấn mạnh margin là
chênh lệch tỷ lệ, không phải xác suất. Không tự nhận dạng hướng phiếu từ metadata.

## 3. Phân biệt nhận dạng và chấm điểm

| Nhận dạng | Ý nghĩa | Khi chấm |
|---|---|---|
| VALID | Một lựa chọn rõ, không có dấu phụ đáng kể | Đúng key: CORRECT; sai key: WRONG |
| BLANK | Mọi tỷ lệ dưới ngưỡng blank | WRONG |
| MULTIPLE | Ít nhất hai lựa chọn đạt fill threshold | WRONG |
| UNCERTAIN | Mờ/không rõ hoặc có dấu phụ | WRONG, có gợi ý review |

“Một câu đúng được 0,5 điểm. Review là tùy chọn; dữ liệu máy ban đầu luôn được
giữ riêng. Không cộng blank/multiple/uncertain thêm lần nữa vào số câu wrong.”

## 4. Thực nghiệm và lựa chọn ngưỡng

| Tập và giai đoạn | Raw | Aligned | Ghi chú |
|---|---:|---:|---|
| Development C07 | 195/200 | 195/200 | blank=.10 |
| Development C08 | 196/200 | 195/200 | blank=.08; fill=.30; margin=.15 |
| Holdout C11 | 195/200 | 195/200 | Cấu hình đã khóa trước đánh giá |

“C08 thử 240 bộ ngưỡng, chỉ trên Development. Thay đổi được chọn sửa một câu
mơ hồ từ VALID thành UNCERTAIN. C11 đạt 97,5% exact match ở mỗi luồng trên
synthetic Holdout. Exact match yêu cầu đúng cả trạng thái lẫn đáp án.”

Không nói “accuracy giấy thật 97,5%” hoặc “400 câu độc lập”: hai luồng là cặp
ảnh của cùng phiếu. C08 là kết quả chọn trên tập phát triển, không phải test độc lập.

## 5. Tích hợp và kiểm thử

“Adapter đã lưu/đọc lại bài mới qua SQLite D. DB giữ tỷ lệ lớn nhất, còn JSON
giữ đầy đủ bốn tỷ lệ cùng cấu hình và metadata. Lịch sử sửa chưa được tích hợp.”

Suite gần nhất: 231 pass, 1 fail cũ. Test fail do binary khác reference 226 pixel,
không nằm trong ROI trên mẫu đang kiểm tra; chưa rõ nguyên nhân gốc. Không dùng
số test pass làm bằng chứng accuracy. Thời gian C11 là thời gian toàn lượt đánh
giá, không có benchmark độ trễ từng phiếu đáng tin để công bố.

## 6. Giới hạn và việc tiếp theo

“Điểm yếu còn lại là tô nhạt có thể mất tín hiệu sau nhị phân hóa, xác minh
hướng/template chưa tự động, chưa có thử nghiệm giấy thật. Nhóm cần thêm ảnh
Form20 có nhãn, nối giao diện A và thống nhất lưu lịch sử review với D.”

Thử nghiệm giấy thật và nghiệm thu C14 vẫn để mở. Viết xong tài liệu C12/C13
không có nghĩa toàn bộ sản phẩm đã hoàn thành.

## Câu hỏi có thể gặp

**Vì sao không giảm ngưỡng thêm?** Ba ca Development có cả bốn ratio bằng 0,
không thể suy ra đáp án từ tín hiệu đã mất. Các ứng viên phải không làm giảm
exact matches hoặc tăng VALID sai nhãn trên hai luồng.

**Vì sao không bỏ UNCERTAIN?** Nó giải thích sự mơ hồ của nhận dạng và giúp
giáo viên review, dù chính sách điểm hiện vẫn chấm WRONG.

**Holdout có chứng minh chạy tốt trên mọi ảnh không?** Không; cùng nguồn synthetic,
khác seed. Cần giấy thật và điều kiện chụp độc lập.

**Toàn bộ code đã ổn chưa?** Code lõi có bằng chứng kiểm thử và demo tích hợp,
nhưng còn một test lỗi, các phần tích hợp chưa xong và giới hạn thực nghiệm.
