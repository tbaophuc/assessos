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
