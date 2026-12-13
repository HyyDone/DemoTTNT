# TrọMây — Chatbot tìm phòng trọ bằng CRF và HMM

Ứng dụng Flask chạy trên máy cá nhân. CRF hoặc HMM nhận diện cụm từ tiếng Việt, Python chuẩn hóa và cập nhật tiêu chí theo phiên, SQL lọc phòng, Qwen2.5 qua Ollama viết một lời gợi ý. Giá, diện tích, tình trạng và tiện ích trên thẻ luôn lấy từ truy vấn. Dữ liệu phòng và câu hỏi đều do dự án mô phỏng.

## 1. Chạy ngay trên Windows PowerShell

Kho đã có mô hình huấn luyện sẵn và báo cáo MySQL. Để chạy lần đầu với Python 3.11, mở PowerShell và dùng các lệnh sau. Nếu đã có môi trường ảo và thư viện, chỉ cần chạy dòng cuối trong thư mục dự án.

```powershell
git clone https://github.com/HyyDone/DemoTTNT.git
Set-Location DemoTTNT
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py --demo --port 5050
```

Mở [chat](http://127.0.0.1:5050/), [quản lý phòng](http://127.0.0.1:5050/rooms) hoặc [so sánh](http://127.0.0.1:5050/compare). Dùng Ctrl+C để dừng máy chủ trong cửa sổ PowerShell đã chạy nó. Nếu cổng bận, đổi số sau `--port` và trong URL.

Chế độ `--demo` dùng SQLite tại `instance/demo.sqlite`, tự nạp 26 phòng. Thay đổi phòng được giữ trên máy trong tệp này. Không có cờ này, ứng dụng dùng MySQL. Cả hai chế độ đều gọi Ollama nếu có dịch vụ. Khi Ollama tắt, vẫn chat và tìm được phòng.

### Cài mới khi chuyển máy

Dùng Python 3.11 64 bit. Không sao chép thư mục .venv giữa các máy. Mở PowerShell trong thư mục có app.py.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m pytest -q
```

Các lệnh gọi Python trực tiếp trong môi trường ảo nên không cần đổi chính sách thực thi PowerShell.

## 2. Kết nối MySQL bằng Workbench

1. Khởi động MySQL Server 8. Mở MySQL Workbench và kết nối máy chủ bằng tài khoản có quyền tạo schema. Kiểm tra tên `tro_ai` chưa được dùng cho dự án khác. Nếu trùng, đổi đồng bộ tên trong hai tệp SQL và .env.
2. Dùng **File → Open SQL Script**, mở `schema.sql`, chạy cả tệp bằng biểu tượng tia sét. Làm tương tự với `seed.sql`. Tải lại danh sách SCHEMAS. Dữ liệu dùng utf8mb4. Bốn bảng gồm areas, rooms, amenities và room_amenities.
3. Kiểm tra trong tab SQL mới.

```sql
SELECT COUNT(*) FROM tro_ai.rooms;
SELECT code,price,available FROM tro_ai.rooms WHERE area='BT' ORDER BY price,code;
```

Lần đầu có 26 phòng, BT03 giá 4.000.000 và BT05 đã thuê. Khởi tạo lặp lại dùng IF NOT EXISTS, INSERT IGNORE và chỉ thêm liên kết tiện ích cho phòng vừa tạo. Có thể thấy cảnh báo khóa trùng khi nạp lại. Không tự đặt lại các phòng đã sửa.

4. Điền .env bằng tài khoản ứng dụng có quyền SELECT trên bốn bảng, INSERT và UPDATE trên rooms, INSERT và DELETE trên room_amenities. Có thể dùng Workbench → Administration → Users and Privileges để cấp quyền trên schema riêng. Không gửi mật khẩu trong chat hoặc đưa .env vào Git.

```dotenv
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_DATABASE=tro_ai
MYSQL_USER=tro_user
MYSQL_PASSWORD=replace_me
FLASK_SECRET_KEY=replace_with_random_secret
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:7b
OLLAMA_TIMEOUT=35
```

Thay thông tin mẫu. Tạo chuỗi cho FLASK_SECRET_KEY bằng `.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"`. Biến môi trường của tiến trình được ưu tiên hơn .env. Khởi động lại Flask sau khi đổi cấu hình hoặc huấn luyện lại.

## 3. Ollama và Qwen2.5

Cài Ollama cho Windows và mở ứng dụng. Nếu cổng 11434 chưa có dịch vụ, chạy `ollama serve` trong một cửa sổ khác. Trong PowerShell của dự án chạy tiếp.

```powershell
ollama pull qwen2.5:7b
ollama list
Invoke-RestMethod http://localhost:11434/api/tags
$body = @{model='qwen2.5:7b'; messages=@(@{role='user';content='Xin chao'}); stream=$false} | ConvertTo-Json -Depth 5
(Invoke-RestMethod -Method Post -Uri http://localhost:11434/api/chat -ContentType 'application/json' -Body $body).message.content
```

Nếu máy chỉ có qwen2.5:3b, có thể tạm đổi OLLAMA_MODEL thành qwen2.5:3b rồi chạy lại Flask. Lần nạp đầu chậm có thể tăng OLLAMA_TIMEOUT (giây). Backend chỉ gửi tiêu chí và tiện ích của phòng rẻ nhất sau lọc. Qwen được yêu cầu tránh số liệu. Nếu lỗi kết nối, hết thời gian, thiếu model, cấu trúc phản hồi sai hoặc lời tư vấn chứa chữ số hay một số đơn vị tiền, ứng dụng dùng **Mẫu dự phòng**. Đây là bộ lọc đơn giản, lời tư vấn vẫn có thể sai. Ưu tiên thông tin trên thẻ.

## 4. Huấn luyện, đánh giá và chạy bản MySQL

Chấm trên bộ phòng gốc trước khi sửa dữ liệu. Lệnh train ghi đè hai mô hình và split.json. Lệnh evaluate ghi đè report.json sau khi chạy thành công.

```powershell
.\.venv\Scripts\python.exe experiment.py train
.\.venv\Scripts\python.exe experiment.py evaluate
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe app.py
```

Mở [http://127.0.0.1:5000](http://127.0.0.1:5000). Nếu chưa có MySQL, dùng `.\.venv\Scripts\python.exe experiment.py evaluate --demo` để chấm trên một bản SQLite tạm mới. Giao diện ghi rõ nguồn của báo cáo, có thể khác nguồn phòng đang chat. Muốn giữ bản đo cũ, sao lưu artifacts/report.json trước.

Trình đánh giá MySQL đọc và so khớp toàn bộ phòng với catalog.py. Nếu có sai khác, lệnh dừng để tránh so sánh sai. Có thể chọn schema kiểm thử độc lập bằng cách đổi tên ở các bản sao SQL và đặt `$env:MYSQL_DATABASE='tro_ai_test'` trong PowerShell riêng. Chỉ dùng tài khoản có quyền phù hợp. Không cần xóa dữ liệu đã sửa.

## 5. Kịch bản demo

Chọn CRF hoặc HMM trước khi gửi. Ba câu đầu thuộc cùng một cuộc trò chuyện.

| Tin nhắn | Phòng dự kiến |
|---|---|
| Tìm phòng ở Bình Thạnh dưới 4 triệu, có máy lạnh. | BT02 |
| Tăng lên tối đa 4,5 triệu | BT02, BT03, BT04 |
| Chuyển sang Gò Vấp | GV02, GV03 |

Bấm **Cuộc trò chuyện mới** trước mỗi dòng thử độc lập sau.

- “Tìm phòng ở Bình Thạnh” → hỏi ngân sách. Gửi “dưới 4 triệu” → BT01, BT02, BT06. Gửi “tối đa 4 triệu” → thêm BT03.
- “Tìm phòng ở Bình Thạnh dưới 4 triệu, có máy lạnh và ban công.” → không có kết quả. Tiếp tục “Bỏ yêu cầu ban công” → BT02.
- “Go Vap 4tr co may lanh” → GV02. “Q7 3-5tr” trong phiên mới → Q701, Q702.
- Thử thêm một phòng trong **Quản lý phòng** ở bản demo, đổi tình trạng bằng nút sửa. Tìm lại để kiểm tra. Các thẻ cũ là ảnh chụp dữ liệu tại lượt tìm trước.
- Trong **So sánh mô hình**, thay câu mẫu và bấm **So sánh**. Di chuột vào cụm để thấy loại và khoảng ký tự. Mở từng ví dụ lỗi để so nhãn chuẩn với dự đoán.

Giá viết đơn lẻ như 4tr được hiểu là tối đa 4 triệu. “Dưới” loại mốc trên, khoảng giá gồm hai đầu. Mỗi phiên có một khu vực, một ngân sách và danh sách tiện ích cần đồng thời. Có thể thêm tiện ích, gửi “Bỏ yêu cầu máy lạnh” hoặc “Bỏ tất cả tiện ích”. Khi không có phòng, hãy nói rõ tiêu chí mới. Hệ thống không tự tăng giá. Danh mục hữu hạn nên cần kiểm tra tiêu chí đã hiểu, đặc biệt khi dùng địa danh mới hoặc câu có nhiều phủ định.

## 6. Dữ liệu BIO và cách tự bổ sung

- Nguồn mô phỏng nằm ở data/patterns.txt, data_gen.py và catalog.py. Mỗi dòng mẫu là một nhóm gốc. Thay {L} bằng khu vực, {P} bằng cả cụm giá, {A} và {B} bằng tiện ích khác nhau. Bộ sinh dùng seed 372, tạo biến thể không dấu, bí danh và loại văn bản trùng.
- Bản đã sinh là data/bio.jsonl, mỗi dòng một đối tượng UTF-8. Tokenizer dùng khoảng ký tự gốc [start,end), tách dấu câu, tách 4tr thành 4 và tr, giữ 4,5 và 4.000.000. B- mở cụm, I- tiếp tục cùng loại, O là phần ngoài cụm. “ở”, “có” thường là O. Gán cả điều kiện và đơn vị vào PRICE.

```json
{"id":"G081-01","group":"G081","text":"Ở Gò Vấp dưới 4tr","tokens":["Ở","Gò","Vấp","dưới","4","tr"],"tags":["O","B-LOCATION","I-LOCATION","B-PRICE","I-PRICE","I-PRICE"]}
```

- Cách bền vững là thêm dòng mẫu mới cuối patterns.txt, mở rộng các giá trị trong catalog.py hoặc PRICES khi cần, rồi chạy `.\.venv\Scripts\python.exe data_gen.py`, train và evaluate. Khi thay đổi danh mục phòng, chạy `.\.venv\Scripts\python.exe make_seed.py` để tạo lại seed.sql và điều chỉnh các ca kỳ vọng nếu cần.
- Có thể thêm trực tiếp dòng JSON với ID duy nhất và group chung cho các biến thể cùng gốc. Lần chạy data_gen.py sau sẽ thay toàn bộ tệp, vì vậy hãy lưu riêng các dòng thủ công. Hàm corpus() kiểm tra ID, text, token, số nhãn và chuyển BIO trước huấn luyện.

## 7. Cách đo và giới hạn

80 nhóm được xáo trộn với seed 2026 rồi chia 56/12/12. Danh sách nhóm, số mẫu, mã băm dữ liệu, cấu hình và điểm validation lưu trong artifacts/split.json. Mỗi mô hình chỉ fit trên train. Chọn Micro-F1 cao nhất trên validation, phá hòa bằng tỷ lệ câu đúng. CRF dùng L-BFGS, c1 = 0,02 và thử c2 trong {0,01, 0,1, 0,5}. HMM thử hệ số làm trơn cộng trong {0,001, 0,01, 0,1}. Cả hai dùng chung biểu diễn số và chữ bỏ dấu. HMM dùng từ ngoài từ vựng <UNK>, chuyển BIO hợp lệ và Viterbi miền log.

Một cụm đúng cần trùng ID câu, vị trí đầu, cuối và loại. Precision là số cụm đúng chia số dự đoán, Recall chia số chuẩn. Micro-F1 tính trên tổng cụm. Một câu đúng nếu mọi cụm đều khớp. Độ trễ đo bằng perf_counter_ns sau khi nạp và làm nóng, từ token sẵn có đến nhãn, gồm tạo đặc trưng, không tính SQL, Qwen hoặc giao diện. 16 ca data/cases.json chấm riêng toàn bộ danh sách mã theo thứ tự giá rồi mã, trước Qwen. Thiếu tiêu chí được chấm sai kể cả khi đáp án rỗng.

### Kết quả bản bàn giao

Python 3.11.3, MySQL 8.0.44 cục bộ tách biệt, 1.124 câu train, 247 câu validation, 268 câu test với 604 cụm. Mô hình được chọn có c2 = 0,01 và alpha = 0,001.

| Chỉ số | CRF | HMM |
|---|---:|---:|
| Precision | 99,34% | 95,35% |
| Recall | 99,34% | 95,03% |
| Micro-F1 | 99,34% | 95,19% |
| F1 khu vực | 100% | 96,30% |
| F1 giá | 100% | 96,93% |
| F1 tiện ích | 98,57% | 93,53% |
| Câu đúng toàn bộ | 264/268 | 244/268 |
| Trung vị ms/câu | 0,0323 | 0,0878 |
| Đúng danh sách phòng MySQL | 16/16 | 16/16 |

Từ vựng và cách viết dùng chung giữa các mẫu mô phỏng nên điểm có thể cao hơn khi triển khai với người thuê thật. 16 ca tra cứu là kiểm tra chức năng quy mô nhỏ. Thời gian thay đổi theo máy và tải nền. Kết quả này không đánh giá chất lượng câu văn Qwen.

## 8. Bản đồ mã nguồn

| Tệp | Vai trò |
|---|---|
| app.py, templates/index.html, static/ | Flask, Jinja2, ba màn hình HTML, CSS, JavaScript fetch và SVG nội bộ |
| nlp/shared.py, nlp/models.py | Tách token, BIO, chuẩn hóa, cập nhật tiêu chí, CRF và HMM |
| db.py, catalog.py, schema.sql, seed.sql | Truy vấn có tham số, giao dịch ghi phòng, danh mục và dữ liệu mẫu |
| advisor.py | Gọi POST /api/chat, kiểm tra phản hồi và xử lý dự phòng |
| experiment.py, artifacts/ | Huấn luyện, đánh giá, crf.model, hmm.json, split.json, report.json |
| tests/test_app.py | Kiểm thử tự động độc lập với dịch vụ ngoài |

Ứng dụng chỉ lắng nghe 127.0.0.1, chưa có phân quyền quản trị. Dùng cho một máy, không công khai máy chủ Flask. Cookie chứa ID phiên được ký. Lịch sử lưu trong RAM tối đa 100 lượt/phiên và 128 phiên, mất khi khởi động lại. Dữ liệu phòng lưu riêng trong cơ sở dữ liệu.
