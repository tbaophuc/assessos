# C13 — Flowchart OMR

Ngày 22/11/2026; config 0.4-c08-locked. Các sơ đồ Mermaid có thể hiển thị trong
trình xem Markdown hỗ trợ Mermaid. Nét đứt chỉ phần chưa tích hợp hoàn chỉnh.

## 1. Luồng xử lý và phạm vi triển khai

```mermaid
flowchart TD
    A[Ảnh phiếu và metadata] --> B[B: grayscale, Canny, tìm tứ giác, warp]
    B --> V{Caller xác minh hướng và template?}
    B -->|Lỗi xử lý| E[Dừng, báo lỗi; không chấm hoặc lưu]
    V -->|Không hoặc chưa xác minh| E
    V -->|Có| C[C: kiểm tra metadata, ảnh và ROI]
    C -->|Không hợp lệ| E
    C --> N[Đảo binary: mực 255, giấy 0]
    N --> R[80 ROI: đếm pixel và phân loại 20 câu]
    R --> G[Đối chiếu key: CORRECT hoặc WRONG]
    G --> O[Hiển thị điểm và ảnh đánh dấu]
    G --> D[Adapter: xác minh raw và grade]
    D --> J[Ghi JSON đầy đủ]
    J --> S[D: lưu bài mới trong SQLite]
    S --> K[Đọc lại bài và trả archive_path]
    O -.-> UI[A: UI thực tế chưa tích hợp]
    O --> Q{Giáo viên chọn review?}
    Q -->|Có| H[Correction có lý do; giữ raw, tạo effective]
    H --> RG[Chấm lại cùng key và vẽ ảnh có ký hiệu R]
    RG -.-> P[Lưu cập nhật và lịch sử D: chưa tích hợp]
```

Nhánh lưu bài mới nhận raw unreviewed, không nhận output review. Nếu ghi JSON
lỗi thì không gọi DB; nếu DB lỗi sau khi ghi JSON, giữ evidence và kiểm tra ID
trong SQLite. Không coi file JSON tồn tại là lưu DB thành công.

## 2. Phân loại từng câu

```mermaid
flowchart TD
    R[Bốn tỷ lệ A, B, C, D] --> H{Ít nhất hai tỷ lệ ≥ 0.30?}
    H -->|Có| M[MULTIPLE; answer null]
    H -->|Không| L{Tất cả tỷ lệ < 0.08?}
    L -->|Có| B[BLANK; answer null]
    L -->|Không| S{Có đúng một tỷ lệ ≥ 0.30?}
    S -->|Không| U[UNCERTAIN; answer null; needs_review true]
    S -->|Có| W{Có tỷ lệ phụ ≥ 0.08?}
    W -->|Có| U
    W -->|Không| D{Margin < 0.15 ngoài dung sai?}
    D -->|Có| U
    D -->|Không| V[VALID; answer là lựa chọn tô rõ]
```

Các trạng thái khác UNCERTAIN có needs_review=false. Điều kiện margin được giữ
trong code nhưng không quyết định thêm trường hợp với bộ ngưỡng đang khóa.

## 3. Chấm điểm và review tùy chọn

```mermaid
flowchart LR
    R[Record nhận dạng] --> V{VALID và khớp key?}
    V -->|Có| C[CORRECT: 0.5 điểm]
    V -->|Không| W[WRONG: 0 điểm]
    C --> T[Cộng điểm 20 câu: thang 10]
    W --> T
    T --> F[final_score có ngay; review không bắt buộc]
    F --> H{Có correction hợp lệ?}
    H -->|Có| E[Giữ raw, tạo effective và audit]
    E --> R
    H -->|Không| O[Giữ kết quả hiện tại]
```

Vòng chấm lại biểu diễn gọi hàm trên effective records, không ghi đè evidence.
Chức năng lưu lịch sử sửa trong SQLite chưa thuộc flow triển khai hiện tại.

## 4. Đánh giá và tránh dùng Holdout để chọn ngưỡng

```mermaid
flowchart LR
    D[10 Development có nhãn intent] --> B[C07: baseline raw và aligned riêng]
    B --> T[C08: thử 240 bộ ngưỡng]
    T --> C[Chọn ứng viên theo tiêu chí đã định]
    C --> V[Xác minh lại từ ảnh Development]
    V --> L[Khóa config, code và hash input]
    L --> H[C11: 10 Holdout; hai luồng riêng]
    H --> R[Báo cáo kết quả; không chỉnh ngưỡng]
    R -.-> P[Đánh giá giấy thật: chưa thực hiện]
```

Không gộp hai luồng thành 400 câu độc lập: mỗi luồng dùng cùng 200 nhãn của
10 phiếu. Holdout synthetic khác seed vẫn không tương đương đánh giá giấy thật.
