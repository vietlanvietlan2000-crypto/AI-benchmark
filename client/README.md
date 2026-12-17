# AI Bench Client — app cho máy con

App Windows nhỏ (một file `.exe`, khoảng 14 MB, không cần cài Python) để máy con dùng AI đang chạy trên máy chủ **AI Bench** (x86) hoặc **AI Bench Spark** (ARM) qua Internet hoặc mạng LAN.

## Chức năng

- **Trò chuyện:** chọn model của máy chủ, câu trả lời hiện dần từng chữ (có bảng, danh sách, khối code), nút dừng, nút trả lời lại, lịch sử hội thoại lưu trên máy con.
- **Đính kèm file để hỏi:** PDF có lớp chữ, Word (.docx), Excel (.xlsx), PowerPoint (.pptx), txt, md, csv, json, code… App đọc chữ trong file rồi gửi kèm câu hỏi.
- **Dịch:** 10 ngôn ngữ, chọn được văn phong. Văn bản dài được tự cắt thành nhiều đoạn để dịch. Có nút copy và lưu file.
- **Viết & tóm tắt:** tóm tắt ngắn, liệt kê ý chính, viết lại trang trọng hoặc dễ hiểu, sửa chính tả, soạn email trả lời, rút gọn, hoặc tự gõ yêu cầu.

## Dùng trên máy con

1. Chép file `AI Bench Client.exe` sang máy con và chạy.
2. Vào **Cài đặt**, dán **địa chỉ máy chủ** và **khóa API**, bấm **Kiểm tra và lưu**.
   - Lấy 2 thông tin này ở máy chủ: AI Bench → tab **Máy chủ** → bật máy chủ, bật đường hầm, tạo khóa.
   - Địa chỉ có thể dán dạng `abc.trycloudflare.com`, `https://ai.congty.vn` hoặc `192.168.1.18:8766`; app tự thêm `https://` hoặc `http://` và bỏ đuôi `/v1` nếu có.

Khóa API được mã hóa bằng Windows DPAPI (chỉ tài khoản Windows đó giải được). Cấu hình và lịch sử nằm ở `%APPDATA%\AI Bench Client`.

**Yêu cầu:** Windows 10/11 có Microsoft Edge WebView2. Windows 11 có sẵn; Windows 10 cũ nếu thiếu thì cài "WebView2 Runtime" của Microsoft.

**Lần đầu mở có thể bị Windows cảnh báo** ("Windows protected your PC"), vì file chưa có chữ ký số. Bấm *More info → Run anyway*. Máy bật **Smart App Control** có thể chặn hẳn file chưa ký; khi đó cần ký số file `.exe` bằng chứng thư code signing, hoặc tắt Smart App Control.

## Build (trên máy phát triển)

```powershell
powershell -ExecutionPolicy Bypass -File client\build.ps1
```

Kết quả: `client\dist\AI Bench Client.exe`. Môi trường build (pywebview, PyInstaller…) nằm riêng trong `client\.venv`, không ảnh hưởng app chính.

Chạy thử không cần build: `cd client` rồi `uv run python app.py`. Đặt biến môi trường `AIBC_DEBUG=1` để mở DevTools.

## Cấu trúc

- `app.py`: cửa sổ pywebview; gọi API `/v1/models` và `/v1/chat/completions` (stream), đọc file, mã hóa khóa, clipboard, lịch sử.
- `ui.html`: toàn bộ giao diện (HTML/CSS/JS một file).
- `build.ps1`: đóng gói bằng PyInstaller thành một file `.exe`.
- `icon.ico`: biểu tượng app.
