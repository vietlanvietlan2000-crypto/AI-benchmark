# AI Bench

Phần mềm đo hiệu năng card đồ họa (VGA) khi chạy AI. Chạy model bằng **LM Studio** hoặc **Ollama** (chọn lúc cài, đổi được trong app).
Thiết kế theo dạng module để sau này thêm tính năng khác (phân tích email, chat, đọc ảnh X-quang...).

## Cài đặt (Windows 10/11)

Mở **PowerShell** và dán lệnh sau:

```powershell
irm https://raw.githubusercontent.com/vietlanvietlan2000-crypto/AI-benchmark/main/install.ps1 | iex
```

Trình cài đặt hiện tiến độ từng bước và hỏi bạn ở những chỗ cần chọn:

| Bước | Việc làm |
|---|---|
| Tải về | Chọn thư mục cài, tải mã nguồn, cài `uv`, Python và thư viện |
| Chọn runtime | Quét máy tìm LM Studio / Ollama đã cài sẵn rồi gợi ý dùng luôn bên đã có; chọn LM Studio hoặc Ollama (lưu ở `runtime.json`) |
| 1. Phần cứng | Đọc GPU, VRAM, RAM, dung lượng trống từng ổ đĩa |
| 2. Phần mềm | Kiểm tra driver NVIDIA và runtime đã chọn (LM Studio + lệnh `lms`, hoặc Ollama), bật server; thiếu runtime thì hỏi rồi cài bằng `winget` |
| 3. Nơi lưu model | Cho đổi thư mục model của runtime sang ổ khác khi ổ hiện tại sắp đầy (Ollama: biến `OLLAMA_MODELS`) |
| 4. Model | Gợi ý model hợp với VRAM/RAM của máy và tải những model bạn chọn |
| 5. Hoàn tất | Tạo lối tắt ngoài Desktop, mở ứng dụng |

Chạy lại lệnh trên để cập nhật bản mới (kết quả đo trong `results/` được giữ nguyên).
Chạy lại riêng phần kiểm tra máy và tải model: `uv run python -m aibench setup` (thêm `--lang en` để dùng tiếng Anh,
`--runtime ollama` hoặc `--runtime lmstudio` để khỏi hỏi runtime). Cài bằng lệnh `irm … | iex` mà muốn chọn sẵn runtime:
đặt `$env:AIBENCH_RUNTIME = "ollama"` trước khi chạy.
Danh sách model gợi ý nằm ở `aibench/catalog.json` (LM Studio) và `aibench/catalog_ollama.json` (Ollama). Driver NVIDIA không tự cài được, cần tải tại https://www.nvidia.com/drivers.

**Nhận ra LM Studio / Ollama đã cài sẵn** (`aibench/detect.py`): để không cài runtime lần thứ hai, trình cài đặt và app
tìm theo nhiều nguồn: PATH (cả PATH mới lưu trong registry, khi vừa cài mà cửa sổ chưa mở lại), thư mục cài mặc định và
thư mục cùng tên ở gốc mọi ổ đĩa, danh sách *Apps & features* của Windows, file LM Studio tự ghi nơi cài, tiến trình đang
chạy và server đang mở cổng (Ollama 11434, LM Studio 1234; có server là dùng được, kể cả chạy trong Docker / WSL / bản
portable). Lần cài đầu, runtime mặc định là bên đã có trên máy; nếu chọn bên chưa có, trình cài đặt hỏi lại trước khi cài.
Xem nhanh kết quả quét: `uv run python -m aibench detect` (thêm `--json` để xem chi tiết).

## Chạy

Cần có: LM Studio (kèm lệnh `lms`) hoặc Ollama, [uv](https://docs.astral.sh/uv/), driver NVIDIA (`nvidia-smi`) — trình cài đặt ở trên lo các thứ này.

- **Giao diện web:** bấm đúp `run.bat` (hoặc lối tắt ngoài Desktop). Cửa sổ dòng lệnh hiện tiến trình 3 bước: kiểm tra môi trường
  Python (lần đầu phải tải thư viện, có thể mất vài phút), nạp ứng dụng, khởi động máy chủ web; xong hết mới tự mở trình duyệt tại
  http://127.0.0.1:8765. Giữ cửa sổ đó mở trong khi dùng; bấm `run.bat` lần nữa khi app đang chạy thì chỉ mở lại trình duyệt.
  Chạy tay: `uv run python -m aibench serve --open`.
- **Dòng lệnh:**

```
uv run python -m aibench models
uv run python -m aibench modules
uv run python -m aibench run gpu_benchmark -p model=openai/gpt-oss-20b -p runs=3
uv run python -m aibench run vision_benchmark -p model=google/gemma-4-e4b
```

Nếu server chưa bật: bấm nút "Khởi động server" trên giao diện, hoặc chạy `lms server start` (LM Studio) / mở ứng dụng Ollama.

### Chọn runtime: LM Studio hay Ollama

Ô chọn runtime nằm trên thanh trạng thái (cạnh đèn trạng thái). Đổi runtime thì:
- model đang nạp của runtime cũ được gỡ khỏi VRAM để runtime mới có chỗ;
- danh sách model, thư mục model và các hướng dẫn trên giao diện đổi theo runtime;
- chatbot: chỉ mục tài liệu lập bằng model embedding của runtime cũ (tên model mỗi runtime khác nhau), nên chọn model
  embedding của runtime mới rồi bấm "Cập nhật chỉ mục";
- mỗi kết quả benchmark ghi runtime đã dùng (cột GPU trong Lịch sử, bảng so sánh), để so sánh cùng model, cùng GPU
  giữa LM Studio và Ollama.

Khác nhau đáng chú ý:

| | LM Studio | Ollama |
|---|---|---|
| Tải model | Giao diện LM Studio hoặc `lms get` | `ollama pull gemma3:4b` (thư viện ollama.com) |
| Ngữ cảnh | Đặt lúc nạp model (`lms load -c`) | Gửi kèm mỗi yêu cầu (`num_ctx`), app tự giữ đúng con số để Ollama không nạp lại |
| Chạy song song | Các yêu cầu chia chung ngữ cảnh đã nạp | Mỗi yêu cầu có ngữ cảnh riêng (`OLLAMA_NUM_PARALLEL`) |
| Chọn GPU | LM Studio → ⚙ Hardware → GPU | Biến `CUDA_VISIBLE_DEVICES` trước khi mở Ollama |
| Model OCR | `chandra-ocr-2` | Bản `-instruct` của Qwen-VL, vd. `qwen3-vl:8b-instruct` (bản thường chỉ suy nghĩ, không chép chữ) |

Biến môi trường `AIBENCH_RUNTIME=lmstudio|ollama` ghi đè lựa chọn (ô chọn trên giao diện bị khóa).

Kết quả mỗi lần chạy lưu thành file JSON trong `results/` và hiện ở mục Lịch sử.

## Lưu kết quả lên Google Drive

Kết quả vẫn nằm trong thư mục `results/` trên máy. Ở mục Lịch sử có thêm:

- **☁ Đẩy lên cloud:** chép lên thư mục Google Drive các kết quả đang tick; không tick dòng nào thì chép mọi kết quả đang hiện
  theo bộ lọc. Kết quả đã có trên cloud và giống hệt thì bỏ qua. Dòng đã có trên cloud mang dấu ☁.
- **⤓ Lấy từ cloud:** chép về `results/` các kết quả trên cloud mà máy chưa có (không ghi đè kết quả trên máy).

**Cài một lần** (bấm **⚙ Cài đặt cloud** để xem hướng dẫn ngay trên giao diện):

1. Bấm **Sao chép script**, mở https://script.google.com bằng tài khoản Google có quyền sửa thư mục Drive, tạo dự án mới,
   xóa nội dung có sẵn, dán script vào và bấm Lưu. Script (`aibench/cloud_script.gs`) đã điền sẵn thư mục Drive và khóa bí mật của máy.
2. **Triển khai → Tùy chọn triển khai mới → Ứng dụng web**; Thực thi với tư cách: **Tôi**; Người có quyền truy cập: **Bất kỳ ai**.
   Bấm Triển khai và cho phép quyền Google Drive.
3. Chép **URL ứng dụng web** (`https://script.google.com/macros/s/…/exec`) dán vào ô trong AI Bench, bấm **Lưu**.

Link script và khóa lưu trong `cloud.json` (không đưa lên GitHub). Không có khóa thì không ai đọc/ghi được dù biết link.
Máy khác muốn dùng chung thư mục: chép `cloud.json` sang, hoặc cài thêm một script cho máy đó.
Thư mục Drive đặt trong `aibench/cloud.py` (`FOLDER_ID`).

## Điện năng tiêu thụ

Mọi chức năng đều đo lượng điện GPU tiêu thụ (Wh), tính bằng cách cộng dồn công suất × thời gian từ các mẫu
`nvidia-smi` lấy mỗi 0,5 giây:

| Chức năng | Chỉ số điện |
|---|---|
| Mọi module (tự động) | Điện GPU tiêu thụ cả lần chạy, kể cả lúc nạp model |
| Benchmark GPU | Điện từng kịch bản, điện mỗi 1.000 token |
| Benchmark hình ảnh | Điện từng độ phân giải, điện mỗi ảnh |
| Phân tích hóa đơn | Điện từng hóa đơn (ghi dưới mỗi ảnh), điện trung bình mỗi hóa đơn |

Thanh trên cùng của giao diện hiện công suất GPU tức thời (W). Module mới tự có chỉ số "cả lần chạy";
muốn đo riêng một đoạn thì dùng `mark = ctx.gpu.mark()` rồi `ctx.gpu.energy_wh(mark)`.

Đây chỉ là điện của card đồ họa, **không gồm CPU, màn hình và phần còn lại của máy**. 1.000 Wh = 1 kWh = 1 số điện.

## Benchmark GPU đo những gì

| Kịch bản | Mục đích |
|---|---|
| Sinh ngắn | Tốc độ sinh (tok/s) và độ trễ token đầu tiên (TTFT) |
| Ngữ cảnh dài | Tốc độ GPU đọc prompt ~2700 token |
| Sinh dài | Tốc độ khi chạy ổn định, kèm % GPU, nhiệt độ, công suất |
| Song song ×N | Tổng thông lượng khi nhiều yêu cầu chạy cùng lúc |

**Điểm tổng** = 10 × trung bình nhân của (tok/s sinh ngắn, tok/s sinh dài, tok/s song song, tok/s đọc prompt ÷ 10).
Điểm chỉ so sánh được giữa các lần chạy **cùng model, cùng tham số**.

Lưu ý khi đọc số:
- Tốc độ đọc prompt là xấp xỉ (số token prompt ÷ TTFT).
- Thời gian nạp model chỉ đo khi model chưa nạp sẵn lúc bấm Chạy.
- Với model "suy nghĩ" (gpt-oss, qwen), token suy nghĩ cũng được tính là token sinh ra.
- Model lớn hơn VRAM sẽ tràn sang RAM/CPU và chậm hẳn — xem cột VRAM đỉnh và % GPU để nhận biết.

## Benchmark phân tích hình ảnh đo những gì

Phần mềm tự vẽ ảnh test vuông ở nhiều độ phân giải (mặc định 448, 896, 1344, 2048 px) và gửi tới model thị giác.
Mỗi ảnh có nội dung ngẫu nhiên đã biết đáp án, nên chấm được cả tốc độ lẫn độ chính xác:

| Trong ảnh | Model phải làm | Kiểm tra |
|---|---|---|
| 3–8 hình tròn màu | Đếm số hình | Khả năng nhận biết vật thể |
| Mã lớn 6 ký tự | Đọc lại mã | Đọc chữ (OCR) |
| Dãy 5 chữ số nhỏ ở đáy ảnh | Đọc lại dãy số | Nhìn chi tiết nhỏ |

Kết quả gồm: số ảnh/phút, thời gian tới token đầu (gồm thời gian mã hoá ảnh), số token mỗi ảnh chiếm,
tỉ lệ đúng từng loại câu hỏi, VRAM, nhiệt độ, công suất.

**Điểm tổng** = số ảnh/phút × tỉ lệ trả lời đúng.

Trên giao diện, từng ảnh hiện ra ngay lúc AI đang xem, kèm câu trả lời của AI so với đáp án (✓/✗).
Các ảnh này được lưu cùng kết quả nên xem lại được trong Lịch sử; bấm vào ảnh để phóng to.
Module khác cũng dùng được cơ chế này: gọi `ctx.show(...)` khi đang chạy và trả về `images` trong kết quả.

Lưu ý: tốc độ phụ thuộc nhiều vào việc model có "suy nghĩ" trước khi trả lời hay không, nên chỉ so sánh
giữa các GPU khi dùng cùng model. Ảnh test là ảnh tổng hợp đơn giản, không đại diện cho ảnh y tế thật.

## Phân tích hóa đơn bán lẻ

| | Thư mục |
|---|---|
| Hóa đơn: ảnh (jpg, png, webp, bmp, tif, gif) hoặc PDF | `Invoice_Ana/Raw_invoice` |
| File Excel mẫu (dùng file `.xlsx` đầu tiên, dòng 1 là tiêu đề cột) | `Invoice_Ana/Template invoice` |
| File kết quả `Thong ke hoa don <ngày-giờ>.xlsx` | `Invoice_Ana/Ket qua` |

Chọn "Phân tích hóa đơn bán lẻ" trên giao diện rồi bấm Chạy. Ô "Số lượng hóa đơn cần chạy" giới hạn số hóa đơn
(0 = tất cả, theo thứ tự tên file); các nút "Chạy 10 / 20 / 30 hóa đơn" điền số và chạy luôn. Hoặc dùng dòng lệnh
(thêm `-p limit=10` để giới hạn):

```
uv run python -m aibench run invoice_analysis -p model=qwen/qwen3.8-27b
```

**Hóa đơn PDF:** mỗi file PDF là 1 hóa đơn. Các trang được chuyển thành ảnh (cạnh dài ~2.048 px) và gửi cùng lúc cho model,
tối đa 4 trang đầu (hóa đơn dài hơn thì bỏ phần sau, nhật ký có ghi). PDF có lớp chữ (hóa đơn điện tử xuất từ phần mềm)
thì chữ đó được gửi kèm để model đối chiếu số hóa đơn, mã số thuế, số tiền – chính xác hơn chỉ đọc ảnh; PDF scan chỉ có
ảnh. Thẻ kết quả hiện trang đầu kèm số trang và có lớp chữ hay không. PDF hỏng hoặc có mật khẩu được báo lỗi riêng,
không làm dừng cả lô.

Model thị giác đọc từng hóa đơn và trả về JSON; phần mềm hiện bảng thống kê lên màn hình và ghi đúng bảng đó
vào bản sao của file mẫu. Mỗi dòng hàng hóa là 1 dòng; thông tin chung của hóa đơn lặp lại ở từng dòng.
Mỗi lần chạy tạo 1 file Excel mới, không ghi đè file cũ.

Thứ tự cột ghi ra cố định theo file mẫu hiện tại (A→R: mã hóa đơn, bên bán, bên mua, hình thức thanh toán,
dòng hàng, tổng tiền bằng chữ). Nếu đổi thứ tự cột trong file mẫu thì phải sửa `to_rows()` trong
`aibench/modules/invoice_analysis.py`.

**Phải kiểm tra lại kết quả.** Chữ in và con dấu đọc khá đúng, nhưng chữ viết tay vẫn sai đáng kể,
nhất là với model nhỏ. Ảnh chụp/scan càng nét thì càng đúng.

## Chatbot hỏi đáp tài liệu

Bấm **Chatbot** trên thanh đầu của giao diện.

1. Bỏ tài liệu vào thư mục `Tai_lieu/`, chia thư mục con tùy ý (ví dụ `Nhan su/`, `San pham/May X5/`).
   Đọc được: `.pdf` (có chữ hoặc bản scan), `.docx`, `.xlsx`, `.txt`, `.md`, `.csv` và file ảnh `.jpg`, `.png`, `.webp`, `.bmp`, `.tif`.
   Thư mục `Tai_lieu/Vi du/` là bộ tài liệu giả lập để thử, xóa đi khi dùng thật.
2. Chọn model lập chỉ mục (embedding) và model OCR, rồi bấm **Cập nhật chỉ mục**.
3. Chọn model trả lời và đặt câu hỏi.

**Lập chỉ mục gồm 5 bước** (giao diện hiện bước đang chạy, có nút **Dừng**):

| Bước | Việc làm |
|---|---|
| 1. Tiếp nhận | Quét thư mục; chỉ xử lý file mới hoặc đã sửa (đổi model embedding thì làm lại tất cả) |
| 2. Lấy chữ | PDF có chữ, Word, Excel, txt/md/csv: đọc thẳng. Trang PDF không có lớp chữ (bản scan) và file ảnh: OCR bằng model thị giác |
| 3. Cắt đoạn | Chia thành đoạn khoảng 900 ký tự, ghi đoạn nằm ở trang / mục / sheet nào |
| 4. Vector hóa | Model embedding đổi mỗi đoạn thành vector |
| 5. Lưu trữ | Ghi vào cơ sở dữ liệu SQLite `rag_index/index.db`, từng tài liệu một |

- **OCR:** dùng model thị giác trong LM Studio, nên chọn model chuyên OCR (ví dụ `chandra-ocr-2`); model thị giác thường (Gemma 4)
  cũng dùng được. Mỗi trang mất khoảng 5–20 giây, ứng dụng OCR 3 trang cùng lúc. Trong lúc OCR, các model khác được gỡ để nhường VRAM;
  OCR xong thì gỡ model OCR rồi mới nạp model embedding.
- **Kết quả OCR được lưu lại** theo nội dung file: đổi model embedding hay lập lại chỉ mục không phải OCR lại.
  Bấm Dừng giữa chừng thì các trang đã OCR và tài liệu đã lưu vẫn còn, lần sau làm tiếp.
- Chọn "Không OCR" thì trang scan bị bỏ qua; tài liệu đó hiện dấu ⚠ kèm số trang chưa OCR.
- Nút **↻** cạnh mỗi tài liệu: đọc, OCR và lập chỉ mục lại riêng tài liệu đó (khi bị lỗi hoặc OCR sai), các tài liệu khác giữ nguyên. Tài liệu đọc lỗi lần trước cũng được tự đọc lại khi bấm "Cập nhật chỉ mục".
- Khi đang lập chỉ mục thì không chat và không chạy benchmark được (cùng dùng GPU).
- OCR vẫn có thể đọc sai (chữ viết tay, bản scan mờ). Trong khung xem nguồn, đoạn lấy từ OCR có nhãn **OCR** để biết mà kiểm tra lại.

Mỗi câu hỏi đi qua hai bước: tìm các đoạn gần câu hỏi nhất để biết **tài liệu nào liên quan** (tên thư mục và tên file cũng được
tính vào), rồi đưa cho AI **đọc trọn tài liệu đó**; tài liệu dài quá ngữ cảnh thì chỉ đưa các đoạn liên quan kèm đoạn liền kề.
Dưới mỗi câu trả lời có tên tài liệu AI đã đọc, bấm vào để mở file.

**Lịch sử trò chuyện.** Mỗi câu trả lời xong, cả cuộc trò chuyện được tự lưu (kèm nguồn trích dẫn) vào `chat_history/chats.db`
trên máy này (không đưa lên GitHub). Cột "Lịch sử trò chuyện" trong khung chat liệt kê các cuộc trò chuyện theo Hôm nay / Hôm qua /
7 ngày qua / Cũ hơn; bấm vào để xem lại và chat tiếp (AI vẫn hiểu các câu trước), bấm vào trích dẫn vẫn mở được trang tài liệu.
Ô tìm kiếm tìm cả trong tên lẫn nội dung; ✎ đổi tên, 🗑 xóa. Tên tự đặt theo câu hỏi thật đầu tiên (bỏ qua câu chào). Mở lại app
thì cuộc trò chuyện đang dở được mở lại; nút ☰ ẩn / hiện cột lịch sử.

**Trò chuyện tự nhiên.** Trước khi tra cứu, chatbot phân loại tin nhắn: câu chào hỏi, cảm ơn, hỏi "bạn làm được gì", hay yêu cầu
tóm tắt / dịch / lập bảng từ câu trả lời trước thì đáp lại ngay như trò chuyện bình thường, không tra tài liệu (dưới câu trả lời ghi
"💬 Trò chuyện"). Câu xã giao rõ ràng được nhận ra tức thì; câu khác do chính model trả lời phân loại (khoảng 2–3 giây), đồng thời viết lại
câu hỏi nối tiếp như "còn thai sản thì sao?" thành câu tìm kiếm đầy đủ để tìm đúng tài liệu. Khi phân vân, chatbot chọn tra tài liệu.

**Tìm bằng hai ngôn ngữ.** Tài liệu kỹ thuật (datasheet, tiêu chuẩn, bản vẽ) thường viết tiếng Anh, còn người dùng hỏi tiếng Việt.
Câu tìm kiếm được dịch thêm sang tiếng Anh theo thuật ngữ kỹ thuật ("áp suất… chế độ bình thường" → "pressure… normal condition"),
giữ nguyên mã thiết bị và con số; mỗi câu tự xếp hạng tài liệu rồi trộn thứ hạng, nên datasheet tiếng Anh không bị các tài liệu tiếng Việt
cùng chủ đề (cùng mã máy) lấn át, và ngược lại.

**Trích dẫn nguồn.** Mỗi ý trong câu trả lời có số nguồn dạng `[2]`. Dưới câu trả lời liệt kê từng nguồn kèm vị trí:
trang (PDF), mục theo tiêu đề (Word, Markdown), sheet (Excel). Bấm vào số hoặc dòng nguồn để mở khung xem tài liệu.
Nút "Mở file gốc" mở file bằng ứng dụng mặc định.

- **PDF và file ảnh** mở ở tab **📄 Trang gốc**: hiện đúng trang AI đã dùng như bản in, chỗ AI lấy thông tin được **tô vàng**
  ngay trên trang. Thanh trên cùng có nút chuyển trang, ô nhập số trang và các nút nhảy nhanh tới những trang AI đã dùng.
  - PDF có chữ: vị trí tô lấy chính xác từ lớp chữ của PDF.
  - Trang scan / ảnh: app dùng **RapidOCR** (chạy trên CPU, cài sẵn cùng app) dò vị trí từng ô chữ ngay trên ảnh trang, rồi tô
    đúng các ô khớp câu trả lời (vd. "Pressure / bar A / 26.5 / 41.4 / 129.5"). Cách này dùng được với mọi model OCR (cả Qwen-VL vốn
    không trả tọa độ). Mỗi trang dò 1 lần (~3–6 giây lần mở đầu), kết quả lưu trong `rag_index/index.db`. Chữ in quá mờ mà RapidOCR
    đọc không ra thì app dùng khung khối chữ của chandra-ocr (nếu trang từng được OCR bằng model này), dò thêm trên ảnh để tìm hàng
    bảng / dòng chữ.
  - Tô theo độ phủ: dòng khớp nhất trước, rồi thêm các dòng mang thêm số liệu / từ mới của câu trả lời (vd. hàng tiêu đề điều kiện
    và các hàng áp suất), không tô các hàng na ná nhau.
  - AI tóm tắt / diễn đạt lại nên không dòng nào khớp rõ: tô tối đa 3 dòng gần nhất và ghi chú rõ là gần đúng.
- Tab **📝 Văn bản** (và Word, Excel, Markdown, txt): hiện chữ đã trích của cả tài liệu, đoạn được trích dẫn có nền vàng,
  dòng khớp với câu trả lời được tô đậm hơn.

**Bảng, Excel, biểu đồ.** Yêu cầu "lập bảng…" thì AI trả về bảng, dưới bảng có nút **Xuất Excel**. Yêu cầu "vẽ biểu đồ cột / đường / tròn…"
thì giao diện vẽ biểu đồ, nút **Xuất Excel (kèm biểu đồ)** tạo file có cả số liệu lẫn biểu đồ Excel.

**Tìm kiếm qua internet.** Tick "Tìm kiếm qua internet" thì câu hỏi được gửi tới máy tìm kiếm (thư viện `ddgs`, không cần khóa API),
AI đọc vài trang kết quả đầu và trả lời kèm link nguồn. Mặc định tắt vì câu hỏi sẽ rời khỏi máy. Nguồn tìm kiếm miễn phí có lúc
không phản hồi; khi đó hỏi lại sau ít giây. Có thể bật cùng lúc với tra cứu tài liệu.

**Chọn model theo VRAM.** Đầu thẻ Chatbot có ô **💡 Gợi ý cho máy này**: app đọc VRAM của GPU và dung lượng các model đã tải,
đề xuất bộ ba model trả lời / lập chỉ mục / OCR hợp nhất, nút **Dùng gợi ý này** chọn cả ba một lần. Trong ba ô chọn model, mỗi
model có nhãn ✓ vừa máy / △ vừa sát VRAM / ✗ quá lớn. Model trả lời và model lập chỉ mục chạy **cùng lúc** khi hỏi đáp nên được
tính chung VRAM (ngữ cảnh 16K + 4K); model OCR chạy **một mình** (app gỡ các model khác khi OCR). Thiếu model nên có thì ô gợi ý
nhắc tải trong LM Studio. Bảng tham khảo (bản nén Q4, tính cả bộ nhớ ngữ cảnh):

| VRAM | Model trả lời | Model lập chỉ mục | Model OCR | Ngữ cảnh tự chọn |
|---|---|---|---|---|
| 8 GB | Gemma 4 E4B (~6,3 GB) | Qwen3-Embedding-0.6B (~0,6 GB)¹ | chandra-ocr-2 (~3,6 GB) | 8K |
| 12 GB | Gemma 4 12B QAT (~7,2 GB) | Qwen3-Embedding-0.6B¹ | chandra-ocr-2 | 16K |
| 16 GB | Gemma 4 12B QAT | Qwen3 Embedding 8B (~4,7 GB) | chandra-ocr-2 | 16K |
| 24 GB | gpt-oss-20b (~12 GB) | Qwen3 Embedding 8B | chandra-ocr-2 | 16–32K |
| 32 GB | Gemma 4 31B (~20 GB) hoặc Qwen3.8 27B (~18 GB) | Qwen3 Embedding 8B | chandra-ocr-2 | 32K |
| 48–64 GB | Gemma 4 31B / Qwen3.8 27B | Qwen3 Embedding 8B | chandra-ocr-2 | 64K |
| 96 GB | gpt-oss-120b (~63 GB) | Qwen3 Embedding 8B | chandra-ocr-2 | 64K |

¹ Máy 8–12 GB không chứa nổi Qwen3 Embedding 8B cùng model trả lời. `nomic-embed` / `all-MiniLM` nhỏ nhưng yếu tiếng Việt, nên
tải Qwen3-Embedding-0.6B (đa ngôn ngữ). Đổi model lập chỉ mục thì phải bấm "Cập nhật chỉ mục" một lần (kết quả OCR được giữ, không
phải OCR lại), nên chọn đúng từ đầu. Dung lượng là của bản tải trong LM Studio, có thể chênh tùy bản nén.

Lưu ý:
- Ô "Model lập chỉ mục" liệt kê mọi model trong LM Studio. Nhóm trên dùng được ngay; model ở nhóm dưới bị LM Studio xếp
  là model chat, muốn dùng thì trong LM Studio mở My Models → ⚙ của model → "Override Domain Type" → "Embedding".
- Model embedding quyết định việc tìm đúng tài liệu. Với tiếng Việt nên dùng model đa ngôn ngữ (Qwen3 Embedding, bge-m3); `nomic-embed` yếu hơn.
- PDF scan (chỉ có ảnh) cần chọn model OCR khi lập chỉ mục; chưa OCR thì trong danh sách hiện dấu ⚠.
- Ngữ cảnh của model trả lời được chọn theo VRAM còn trống: app hỏi LM Studio ước lượng VRAM (`lms load --estimate-only`) rồi lấy
  mức lớn nhất vừa máy trong 65.536 / 32.768 / 16.384 / 8.192 token (vd. Qwen3.8 27B: 26 GB ở 64K trên card 96 GB; card 16 GB thì
  giữ mức nhỏ để không tràn sang RAM). Model đã nạp sẵn với ngữ cảnh nhỏ mà VRAM còn dư thì được nạp lại một lần (~30 giây).
  Model embedding nạp với 4.096 token.
- Model có chế độ suy nghĩ (Qwen, gpt-oss…) gặp câu hỏi rộng có thể suy nghĩ hàng chục nghìn token. Khi trả lời từ tài liệu, phần
  suy nghĩ + trả lời bị giới hạn 8.192 token; chạm giới hạn hoặc hết ngữ cảnh mà chưa trả lời thì app tự hỏi lại với chế độ suy nghĩ
  tắt (hết ngữ cảnh thì giảm nửa số đoạn tài liệu).
- Nút **Gỡ các model đã nạp** giải phóng VRAM; model cần dùng sẽ tự nạp lại ở câu hỏi kế tiếp. Nên bấm nút này khi model đã được nạp sẵn
  từ nơi khác với ngữ cảnh lớn (ví dụ Qwen3 Embedding 8B tự nạp với 40.960 token chiếm hơn 10 GB VRAM).
- AI vẫn có thể trả lời sai; tên tài liệu nguồn là để người dùng kiểm tra lại.
- Bỏ tick "Tra cứu tài liệu" để chat tự do với model. Hội thoại không được lưu lại.

### Dùng model trên cloud

Chatbot có nút chuyển **💻 Trên máy / ☁ Cloud** ở trên ô chọn model. Bấm **⚙ Model cloud**, chọn dịch vụ, dán khóa API rồi bấm
**Lưu và kiểm tra**: app gọi thử dịch vụ và lấy danh sách model, sau đó các model này hiện trong ô chọn (nhóm theo dịch vụ).

- Dịch vụ có sẵn: OpenAI, Claude (Anthropic), Google Gemini, OpenRouter, DeepSeek, Groq, và "Dịch vụ khác" cho máy chủ bất kỳ theo
  chuẩn API của OpenAI (nhập địa chỉ, thường kết thúc bằng `/v1`).
- Khóa API chỉ lưu trên máy (`llm_cloud.json`, đã loại khỏi git); giao diện chỉ hiện khóa đã che. Gọi model cloud tính phí theo
  bảng giá của từng dịch vụ.
- Chỉ phần trả lời chạy trên cloud: OCR, lập chỉ mục và tìm tài liệu vẫn chạy trên máy. Câu hỏi và các đoạn tài liệu liên quan
  (không phải cả kho tài liệu) được gửi tới dịch vụ cloud.
- Model Claude đời mới bị bộ lọc an toàn từ chối thì máy chủ Anthropic tự chuyển sang model dự phòng (`fallbacks: "default"`).

Mã nguồn: `aibench/rag.py` (đọc file, OCR, chỉ mục, tìm kiếm), `aibench/chat.py` (API), `aibench/websearch.py` (tìm kiếm internet).
Chỉ mục và kết quả OCR lưu ở `rag_index/index.db`.

## Dịch tin

Tab **Dịch tin**: dán link một bài báo (vd. TechPowerUp, Notebookcheck…) rồi bấm **Lấy bài**. App tải trang, tách phần thân bài
(bỏ menu, quảng cáo, bình luận), tải ảnh về máy (ảnh thu nhỏ thì lấy bản lớn), rồi dịch sang tiếng Việt bằng model đang chọn.
Bản dịch hiện dần từng đoạn.

- Model dịch có nút **Trên máy / Cloud** như Chatbot. Model trên máy nên từ 12B trở lên để văn mượt; model 4B dịch đúng ý nhưng
  câu chữ còn cứng.
- **Song ngữ** hiện bản gốc dưới mỗi đoạn dịch. **Lưu HTML** xuất một file có sẵn ảnh bên trong, mở bằng trình duyệt hoặc Word.
  **Dừng** giữa chừng thì phần đã dịch vẫn được lưu; bấm **Dịch tiếp** để dịch nốt.
- Một số trang (vd. videocardz.com) chặn tải tự động bằng Cloudflare; app báo rõ và không tìm cách vượt lớp chặn. Khi đó mở bài trên
  trình duyệt, bấm Ctrl+A, Ctrl+C rồi dán vào ô **Dán nội dung bài**, hoặc lưu trang bằng Ctrl+S (kiểu "Trang web, chỉ HTML") rồi
  chọn file. Nên giữ link ở ô trên để ảnh tải đúng.
- Bài đã dịch lưu ở `translations/` (không đưa lên GitHub). Bản dịch dùng để đọc nội bộ; đăng lại công khai thì cần lưu ý bản quyền
  của trang gốc.

Mã nguồn: `aibench/translate.py` (tải trang, tách bài, dịch), `aibench/llmcloud.py` (model cloud).

## Video: chép lời, tải clip, dịch

Tab **Video**: dán link YouTube (video dài hoặc Shorts), TikTok, Facebook (video, reel) hoặc Instagram (reel, bài đăng) rồi bấm
**Lấy video**. App nhận ra nền tảng ngay khi dán link, đọc tiêu đề, kênh, thời lượng, ảnh bìa và xem video có sẵn phụ đề không.

- **📝 Chép lời** lấy toàn bộ lời nói trong video:
  - Video có sẵn phụ đề (phần lớn video YouTube có phụ đề tự động) thì lấy phụ đề luôn: vài giây, không tốn gì.
  - Không có phụ đề, hoặc chọn **Luôn nghe giọng nói**, thì app tải phần âm thanh rồi chuyển giọng nói thành chữ:
    **Trên máy** bằng Whisper (faster-whisper). Có GPU NVIDIA thì chạy GPU: video 7,5 phút mất khoảng 20 giây trên RTX 5060.
    Không có thì chạy CPU. Lần đầu app tự tải model Whisper (large-v3-turbo 1,6 GB; small 0,5 GB) vào `whisper_models/`.
    Chép lời xong app nhả model ngay để trả VRAM cho LM Studio / Ollama.
    **Cloud** bằng API chép lời của OpenAI (whisper-1) hoặc Groq (whisper-large-v3-turbo), dùng khóa đã nhập ở ⚙ Model cloud.
    Âm thanh được cắt từng đoạn 20 phút trước khi gửi; tính phí theo phút âm thanh.
  - Chọn **Ngôn ngữ nói trong video** nếu Whisper nhận sai ngôn ngữ.
- Bản chép lời xem được ở hai kiểu: **⏱ Có mốc thời gian** (bấm mốc để tua tới đoạn đó) hoặc **📄 Lời thô** (gộp thành đoạn văn
  để lấy kịch bản). Ô **Từ … đến …** chỉ lấy lời trong một khoảng thời gian (gõ `1:30` hoặc bấm ◷ để lấy thời điểm đang phát).
  **📋 Copy** chép đúng phần đang xem vào clipboard; **.txt** / **.srt** lưu thành file.
- **⬇ Tải clip**: chọn chất lượng (tốt nhất, 1080p, 720p, 480p hoặc chỉ âm thanh MP3). App tải và ghép hình + tiếng thành file
  `.mp4` (ưu tiên H.264 + AAC để mở được ở mọi trình phát), lưu ở `videos/<mã video>/` và trình duyệt lưu một bản vào thư mục
  Tải xuống. Có trình phát ngay trong app; dòng đang nói được tô sáng theo video.
- **Dịch sang** 14 ngôn ngữ (Việt, Anh, Trung, Nhật, Hàn, Pháp, Đức, Tây Ban Nha, Bồ Đào Nha, Nga, Thái, Indonesia, Hindi, Ả Rập)
  bằng model **Trên máy / Cloud** như Dịch tin. Xem **Bản gốc**, **Bản dịch** hoặc **Song ngữ**; Copy và .txt/.srt lấy theo kiểu
  đang xem.
- Video cần đăng nhập (Instagram, Facebook hay đòi): bấm **🍪 Cookie**, nạp file `cookies.txt` xuất từ trình duyệt bằng tiện ích
  "Get cookies.txt LOCALLY". File lưu ở `video_cookies/` trên máy, không đưa lên GitHub; nên dùng tài khoản phụ.
- YouTube cần bộ chạy JavaScript **deno** để lấy link video: bản x86 cài deno kèm app; máy Windows ARM tự tải deno bản ARM64
  chính thức (có kiểm tra SHA-256) vào `tools/` ở lần đầu lấy video YouTube.
- Chỉ tải video công khai hoặc video bạn có quyền xem; dùng lại nội dung của người khác cần tôn trọng bản quyền và điều khoản
  của từng nền tảng.

Mã nguồn: `aibench/video.py` (yt-dlp, faster-whisper, API chép lời cloud, dịch).

## Máy chủ AI cho máy con (API chuẩn OpenAI)

Tab **Máy chủ** biến máy này thành máy chủ AI: các máy khác (cùng mạng LAN hoặc ở bất kỳ đâu qua Internet) dùng model đang chạy
trên LM Studio / Ollama của máy này qua **API chuẩn OpenAI**, nên dùng được ngay với thư viện `openai` (Python, JavaScript),
Open WebUI, n8n, Continue, LibreChat, AnythingLLM, Dify…

- **Bật** mở một cổng riêng cho máy con (mặc định 8766) chỉ có `GET /v1/models`, `POST /v1/chat/completions` (có stream) và
  `POST /v1/embeddings`, cùng trang tài liệu API `/docs`. Giao diện quản trị (cổng 8765) vẫn chỉ mở trên máy này: máy con không
  thấy các lệnh xóa dữ liệu, cài đặt hay khóa API cloud.
- **Khóa API**: mỗi máy con / người dùng một khóa (`aib_…`), gửi trong header `Authorization: Bearer <khóa>`. Khóa chỉ hiện đầy đủ
  một lần lúc tạo, app chỉ lưu mã băm; **Thu hồi** có hiệu lực ngay. Mặc định khóa chỉ dùng model trên máy; tích **Cho dùng model
  cloud** thì khóa đó gọi được cả model cloud (`cloud:<dịch vụ>:<model>`), tính phí trên khóa cloud của máy này. Sai khóa 10 lần
  trong 10 phút thì IP đó bị chặn 10 phút.
- App tự nạp model với ngữ cảnh vừa VRAM khi máy con gọi (như Chatbot). **Chạy cùng lúc** giới hạn số yêu cầu xử lý song song,
  yêu cầu khác xếp hàng. Khi đang chạy benchmark, máy con nhận lỗi `server_busy` để kết quả đo không bị sai.
- **Truy cập qua Internet** bằng Cloudflare Tunnel: không cần mở cổng trên router, IP của máy không lộ ra. Lần đầu app tải
  `cloudflared` chính thức từ GitHub (~55 MB, kiểm tra SHA-256) vào `tools/`.
  - **Link tạm**: `https://….trycloudflare.com`, không cần tài khoản, nhưng đổi mỗi lần bật lại.
  - **Tên miền riêng**: trên dash.cloudflare.com → Networking → Tunnels tạo tunnel, lấy token, ở Routes → Published application trỏ tên
    miền (vd. `ai.congty.vn`) tới `http://localhost:8766`; dán token và địa chỉ công khai vào app. Địa chỉ cố định, có HTTPS.
  - **Tự bật khi mở app** để máy chủ luôn sẵn sàng sau khi khởi động lại.
- **Cho máy trong cùng mạng LAN kết nối thẳng** (tùy chọn): cổng máy con nghe trên mọi địa chỉ; bấm **🛡 Mở tường lửa** và đồng ý
  hộp thoại quản trị của Windows để thêm quy tắc tường lửa (mạng Private/Domain).
- **Kết nối từ máy con** có sẵn code mẫu Python, JavaScript, curl và cách điền cho các công cụ, đã điền địa chỉ, model và khóa vừa
  tạo. **Yêu cầu gần đây** ghi khóa nào gọi gì, từ IP nào, mất bao lâu, bao nhiêu token (`gateway_log.jsonl`).
- Cấu hình (mã băm khóa, token tunnel) lưu ở `gateway.json`; hai file này không đưa lên GitHub.

```python
from openai import OpenAI
client = OpenAI(base_url="https://ai.congty.vn/v1", api_key="aib_…")
r = client.chat.completions.create(model="google/gemma-4-e4b", messages=[{"role": "user", "content": "Xin chào"}])
print(r.choices[0].message.content)
```

### Web app cho điện thoại và các tính năng cho máy con

Mở **địa chỉ máy chủ** (vd. `https://….trycloudflare.com` hoặc `https://ai.congty.vn`) bằng trình duyệt điện thoại hoặc máy tính là vào web
app AI Bench: đăng nhập bằng tài khoản (tên, mật khẩu) hoặc khóa API (phiên đăng nhập giữ trong cookie HttpOnly, lần sau không phải nhập lại), rồi **Thêm vào màn hình
chính** để dùng như app thật (Android: Chrome → ⋮; iPhone: Safari → Chia sẻ). Không cần App Store, máy chủ cập nhật là app cập nhật.

- **Trò chuyện**: bật 📚 để hỏi **kho tài liệu dùng chung** trên máy chủ (có trích nguồn, chạm vào số nguồn để xem trang gốc có tô vàng và đoạn được
  trích và ảnh trang PDF), bật 🌐 để tìm thêm trên Internet, hoặc tắt cả hai để trò chuyện bình thường. Đăng nhập bằng
  tài khoản thì lịch sử lưu trên máy chủ, đổi thiết bị vẫn còn; bằng khóa API thì chỉ lưu trên máy đang dùng.
- **Dịch tin**: dán link bài báo, máy chủ lấy bài kèm ảnh và dịch sang tiếng Việt.
- **Video**: dán link YouTube / TikTok / Facebook / Instagram; máy chủ chép lời bằng GPU, dịch bản chép lời, tải clip (xem ngay
  trên điện thoại hoặc tải về).
- **Tài liệu**: xem danh sách tài liệu. Khóa được tích **Cho tải tài liệu lên** (tab Máy chủ) thì tải được file lên; file lưu ở
  `Tai_lieu/Tu may con/` trên ổ cứng máy chủ và tự lập chỉ mục bằng model embedding / OCR của lần lập chỉ mục gần nhất
  (ghi ở `chat_index.json`). Tài liệu chỉ nằm trên máy chủ, không lưu trên máy con.
- Việc dài (dịch bài, chép lời, dịch, tải clip) chạy **nền trên máy chủ**: điện thoại khóa màn hình hay mất sóng thì việc vẫn
  chạy tiếp, mở lại là xem tiếp được.
- **Bài dịch tin và video là của riêng từng người**: mỗi khóa chỉ thấy, chạy việc và tải file của bài / video mình đã lấy (máy chủ ghi ở `gateway_owners.json`); danh sách hiện trên web app lưu ngay trên máy / trình duyệt của người dùng. Kho tài liệu thì dùng chung.
- Máy con không xóa được gì, không mở file trên máy chủ, không thấy cookie hay khóa cloud của máy chủ.

#### Tài khoản, mật khẩu và vai trò

Tab **Tài khoản** trên máy chủ: tạo tài khoản (app tự sinh mật khẩu tạm và soạn sẵn nội dung để gửi), đổi vai trò, khóa, đặt lại
mật khẩu, đăng xuất mọi thiết bị, xóa. Chỉ quản lý được ở máy chủ; cổng máy con không có lệnh quản lý nào.

| | Quản trị | Nhân viên | Khách |
|---|---|---|---|
| Trò chuyện | ✓ | ✓ | ✓ |
| Hỏi đáp tài liệu chung | ✓ | ✓ | Tùy chọn |
| Dịch tin, video | ✓ | ✓ | – |
| Tải tài liệu lên | ✓ | Tùy chọn | – |
| Tự chọn model (cả cloud) | ✓ | – | – |

- **Model cho nhân viên và khách**: quản trị viên chọn một model ở đầu tab Tài khoản; Nhân viên và Khách luôn dùng model đó khi trò
  chuyện, dịch tin, dịch video và không thấy ô chọn model. Máy chủ tự đặt model này vào yêu cầu nên máy con không đổi được. Chưa
  chọn thì Nhân viên và Khách chưa dùng được. Khóa API vẫn tự chọn model như trước.
- Người dùng phải đổi mật khẩu tạm ở lần đăng nhập đầu, sau đó tự đổi trong Cài đặt. Quên mật khẩu thì quản trị viên đặt lại.
- Quyền kiểm tra ở máy chủ; đổi vai trò, khóa tài khoản có hiệu lực ngay với thiết bị đang đăng nhập.
- Mật khẩu chỉ lưu mã băm scrypt. Trong 10 phút: sai 5 lần (cùng tài khoản, cùng IP) thì chặn IP đó với tài khoản đó, sai 20 lần từ
  nhiều IP thì tạm không nhận đăng nhập mới vào tài khoản. Phiên hết hạn sau 30 ngày không dùng (12 giờ nếu không chọn ghi nhớ).
- Vào qua Internet bằng `http://` thì tự chuyển sang `https://`.
- Lịch sử trò chuyện lưu không mã hóa trong `accounts/chats/`: app không có màn hình xem lịch sử của người khác, nhưng ai dùng được
  máy chủ đều mở được file. Nên báo cho người dùng biết. Thư mục `accounts/` không đưa lên GitHub; hãy sao lưu thư mục này.
- Khóa API vẫn dùng như cũ cho phần mềm (n8n, Open WebUI, AI Bench Client…).

API cho các tính năng này (cùng khóa, cùng cổng): `GET /v1/me`, `POST /v1/login`, `POST /v1/password`,
`GET|PUT|DELETE /v1/chats/{id}` (chỉ tài khoản), `GET /v1/docs`, `POST /v1/docs/ask` (NDJSON từng dòng),
`GET /v1/docs/doc?path=`, `GET /v1/docs/page?path=&page=`, `POST /v1/docs/marks` (khung tô vàng trên trang), `POST /v1/docs/upload?name=` (thân yêu cầu là nội dung file), `GET|POST /v1/news`,
`POST /v1/news/{id}/run`, `GET|POST /v1/video`, `POST /v1/video/{id}/transcript|translate|download`;
các lệnh chạy nền trả về job, theo dõi bằng `GET /v1/jobs/{id}?since=n`, hủy bằng `DELETE /v1/jobs/{id}`.

Mã nguồn: `aibench/gateway.py` (API chuẩn OpenAI, khóa, đường hầm), `aibench/remote.py` (tính năng, job, tải lên, web app),
`aibench/web/mobile.html` (web app).

**App cho máy con (không cần lập trình):** thư mục [`client/`](client/README.md) có app Windows `AI Bench Client.exe` gồm trò chuyện, đính kèm file để hỏi, dịch, viết và tóm tắt. Máy con chỉ cần dán địa chỉ và khóa. App dùng được cho cả máy chủ x86 và ARM. Build bằng `powershell -ExecutionPolicy Bypass -File client\build.ps1`.

## Cấu trúc

```
aibench/
  core.py              Module, Param, Context, tự nạp module, chạy và lưu kết quả
  runtime.py           Chọn runtime (LM Studio / Ollama), lưu ở runtime.json
  lmstudio.py          Gọi LM Studio (stream, đo TTFT/tok/s), nạp/gỡ model qua lệnh lms
  ollama.py            Gọi Ollama (API gốc), cùng các hàm với lmstudio.py
  llmcloud.py          Model cloud (chuẩn OpenAI + Claude), khóa API lưu ở llm_cloud.json
  translate.py         Dịch tin: tải bài báo, tách thân bài + ảnh, dịch sang tiếng Việt
  video.py             Video: lấy video YouTube/TikTok/Facebook/Instagram, chép lời (phụ đề / Whisper / cloud), tải clip, dịch
  gateway.py           Máy chủ cho máy con: API chuẩn OpenAI có khóa, Cloudflare Tunnel ra Internet, nhật ký
  accounts.py          Tài khoản web app: mật khẩu, vai trò, phiên đăng nhập, lịch sử trò chuyện theo tài khoản
  remote.py            Máy chủ cho máy con: tra tài liệu, dịch tin, video, job chạy nền, tải tài liệu lên, web app điện thoại
  gpu.py               Lấy mẫu GPU bằng nvidia-smi (%, VRAM, nhiệt độ, công suất)
  server.py            API + chạy job nền (FastAPI)
  __main__.py          Dòng lệnh
  web/index.html       Giao diện (tự vẽ form và kết quả theo mô tả của module)
  modules/
    gpu_benchmark.py   Module benchmark GPU
    vision_benchmark.py  Module benchmark phân tích hình ảnh
    invoice_analysis.py  Module phân tích hóa đơn bán lẻ → Excel
Invoice_Ana/           Ảnh hóa đơn, file Excel mẫu, file kết quả
results/               Kết quả đã lưu
```

Cấu hình qua biến môi trường: `AIBENCH_RUNTIME` (`lmstudio` / `ollama`), `AIBENCH_LM_URL` (mặc định `http://localhost:1234`),
`AIBENCH_OLLAMA_URL` (mặc định `http://127.0.0.1:11434`), `AIBENCH_GPU_INDEX` (số thứ tự GPU theo `nvidia-smi -L`; mặc định là GPU nhiều VRAM nhất).

Máy có nhiều GPU (vd. card lắp sẵn + GPU Dock cắm ngoài): khi chạy benchmark, app đo mọi GPU và chỉ tính GPU mà VRAM tăng lên (GPU đang chạy model). Model đã nạp sẵn từ trước thì app xem tiến trình `llama-server.exe` đang dùng GPU nào. Chọn GPU nào chạy model thì chỉnh trong LM Studio (⚙ Hardware → GPU) hoặc đặt `CUDA_VISIBLE_DEVICES` cho Ollama.

## Thêm tính năng mới

Tạo 1 file trong `aibench/modules/`, không cần sửa server hay giao diện:

```python
# aibench/modules/email_analysis.py
from ..core import Context, Module, Param

class EmailAnalysis(Module):
    id = "email_analysis"
    name = "Phân tích email"
    description = "Tóm tắt và phân loại một email."
    category = "app"
    params = [
        Param("model", "Model", "model"),
        Param("email", "Nội dung email", "textarea", ""),
    ]

    async def run(self, ctx: Context, p: dict) -> dict:
        s = await ctx.lm.chat(p["model"], [
            {"role": "system", "content": "Tóm tắt email, nêu mức độ khẩn cấp và việc cần làm."},
            {"role": "user", "content": p["email"]},
        ], max_tokens=1024)
        return {
            "summary": [{"label": "Tốc độ", "value": round(s.gen_tps, 1), "unit": "tok/s"}],
            "text": s.text,
        }

MODULE = EmailAnalysis()
```

Kiểu tham số hiện có: `model`, `int`, `bool`, `text`, `textarea`, `select`.
`run()` trả về `summary` (ô số liệu), `tables`, `charts`, `text` — giao diện tự hiển thị.

Với phân tích ảnh (X-quang): `ctx.lm.chat()` nhận `messages` chuẩn OpenAI nên gửi được ảnh dạng
`{"type": "image_url", "image_url": {"url": "data:image/png;base64,..."}}` tới model thị giác
(các model ghi "thị giác" trong danh sách). Việc còn thiếu là thêm kiểu tham số `image` (ô tải ảnh) vào giao diện.

## Giấy phép

Miễn phí theo giấy phép [MIT](LICENSE): ai cũng được dùng, sửa và chia sẻ lại, kể cả cho mục đích thương mại, miễn là giữ dòng ghi bản quyền.
