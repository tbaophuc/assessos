# C13 — Flowchart Member C và toàn hệ thống OMR

Cập nhật ngày 30/11/2026. Hai sơ đồ mô tả trạng thái đã đối chiếu với code trong workspace.

## 1. Member C · Nhận dạng, chấm điểm và duyệt bài

```mermaid
flowchart TD
    IN["Ảnh đã căn chỉnh + template đã xác minh"] --> ROI["Với mỗi câu, lấy 4 vùng A–D theo template"]
    ROI --> F["Tính Fill Ratio từng ô = số pixel mực / số pixel trong vùng"]
    F --> CL{"Phân loại từ 4 tỷ lệ"}
    CL --> V["VALID<br/>Một lựa chọn rõ"]
    CL --> B["BLANK<br/>Bỏ trống"]
    CL --> M["MULTIPLE<br/>Tô nhiều ô"]
    CL --> U["UNCERTAIN<br/>Dấu tô chưa rõ"]
    V & B & M & U --> RAW["Giữ kết quả máy đọc và 4 tỷ lệ của từng câu"]
    RAW --> G["So với đáp án đúng mã đề<br/>Chỉ VALID và khớp đáp án mới tính đúng"]
    G --> S["Điểm = 10 × số câu đúng / tổng số câu"]
    S --> Q{"Có chỉnh sửa thủ công?"}
    Q -->|Có| R["Ghi câu sửa và lý do<br/>Chấm lại với cùng bộ đáp án"]
    R --> O["Xuất điểm và ảnh đánh dấu"]
    Q -->|Không| O
```

Nhận dạng dùng ảnh và template. Bộ đáp án được dùng từ bước chấm điểm. Với cấu hình hiện tại, ngưỡng trống là 0,08, ngưỡng tô là 0,30 và chênh lệch tối thiểu là 0,15. Người duyệt có thể sửa bất kỳ câu nào và kết quả gốc được giữ lại.

## 2. Toàn hệ thống · Từ ảnh phiếu đến kết quả đã lưu

```mermaid
flowchart TD
    T["Giáo viên"] --> CLI["Demo / CLI · Chọn ảnh, mẫu phiếu và đáp án"]
    T --> A["Member A · React + TypeScript<br/>Chọn và xem trước ảnh tại trình duyệt"]
    A --> API["Member A · FastAPI"]
    API --> INS["POST /api/sheets/inspect<br/>Kiểm tra ảnh JPG/PNG và trả kích thước"]
    API -->|POST /api/sheets/grade · Form20| B
    CLI --> I{"Loại đầu vào"}
    I -->|Ảnh gốc Form20| B["Member B · Tìm biên giấy, căn phối cảnh<br/>Tạo ảnh xám và ảnh nhị phân"]
    B --> K{"Đã xác minh căn chỉnh, hướng và mẫu?"}
    K -->|Chưa đạt| E["Dừng xử lý phiếu"]
    K -->|Đạt| C["Member C · Đọc ô A–D và chấm theo đáp án"]
    I -->|Demo 40/120 câu| P["Ảnh đã căn sẵn từ PDF + template tương ứng"]
    P --> C
    C --> O["Xuất kết quả và ảnh chấm"]
    C -->|Form20| J["Adapter C → D · Ghi bằng chứng JSON"]
    J --> D[("Member D · SQLite lưu bài và kết quả gốc")]
    D --> H{"Giáo viên sửa bài đã lưu?"}
    H -->|Có| R["C chấm lại · D lưu đáp án mới, lý do và lịch sử"]
    R --> X["Mở lại bài và xuất phiếu theo kết quả đã lưu"]
    H -->|Không| X
```

Nét liền biểu thị chức năng có trong mã nguồn. React đã gửi ảnh đến FastAPI qua proxy Vite. FastAPI đã gọi pipeline B/C để chấm thử Form20; nhánh SQLite hiện chạy riêng ngoài web. Vite đã cấu hình proxy cho đường dẫn `/api`. Backend SQLite của project hỗ trợ lưu, duyệt và mở lại bài 20 câu. Hai demo 40 và 120 câu đã kiểm tra luồng đọc, chấm và xuất ảnh trên phiếu tô bằng phần mềm.
