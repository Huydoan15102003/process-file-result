# Quy trình chống overfit (chờ duyệt)

Ngày: 2026-11-03. Áp dụng cho mọi bước có đo kết quả (M2–M6 trong `ke_hoach_excel.md`).

**Mục tiêu:** con số báo cho PM phải là con số trên dữ liệu **chưa từng dùng để sửa code**.

**Chấp nhận sai số:** hệ thống được phép sai trong một ngân sách lỗi đặt trước. Không sửa code để một test case đạt 100%.

## 0. Bài toán: chung cho nghiệp vụ sale, không cho một công ty

Đơn vị đo tính tổng quát là **công ty**. Mỗi bộ dữ liệu là một công ty sale khác nhau, với file, cách đặt tên và quy tắc khác nhau. Hệ thống phải xử lý được file của **một công ty chưa từng thấy**, không cần ai viết cấu hình cho công ty đó.

- **Lần chạy đo không có config riêng của công ty.** Không có danh sách mã, không có tên cột, không có quyết định của admin. Kiến thức riêng của công ty (cột nào là giá bán, campaign nào còn hạn, quy tắc giá) phải đến từ **chính file của công ty đó**: M3 gắn quy tắc vào bảng, M4 đọc quy tắc.
- **`config/<domain>/` chỉ giữ cái đúng cho mọi công ty của domain.** Ví dụ: nhãn dòng tổng của báo giá tiếng Nhật. Cấu hình kiểu một công ty nằm ở `config/_drafts/` và không code nào đọc. Một từ chỉ được đưa vào `config/sales/` khi nó xuất hiện ở ≥ 2 công ty.
- **Holdout = công ty mới.** Báo cáo ghi điểm **theo từng công ty**, cùng mức chênh giữa công ty dev và công ty mới. Hệ thống tổng quát thì điểm không tụt mạnh khi đổi công ty.
- **Cần thêm công ty.** Hiện có 3 công ty sale: `kintai_ja` (phần mềm SaaS), `sales` (thiết bị an ninh / tổng đài), `usedpc_en` (PC cũ, tiếng Anh). `hr` không phải sale; nó chỉ dùng để kiểm việc tái dùng sang domain khác (M6). Slide của PM còn nêu bán bất động sản. Khi hết holdout, agent mù tạo bộ dữ liệu của **các công ty sale mới**: bất động sản, phần mềm theo license, bán buôn… theo mục 6.

## 1. Vấn đề đã xảy ra (M2–M3, 2026-11-03)

- **Sửa trên dữ liệu đang đo.** Cả 6 lần sửa của M3 đều do nhìn kết quả bộ kintai, và đều được kiểm lại trên chính bộ kintai. Con số "74/74" chỉ là số trên tập phát triển.
- **Ngưỡng vừa khít dữ liệu đang có.** `ADJACENT_ROWS = 3`: ghi chú đầu tiên nằm đúng 3 dòng dưới bảng.
- **Người viết code tự chấm, bằng mắt.** Không có rubric viết trước khi chạy.

## 2. Chia dữ liệu: dev / holdout, và sổ theo dõi

| Vai | Được làm | Không được làm |
|---|---|---|
| **dev** | Chạy bao nhiêu lần cũng được; xem lỗi; sửa code | Báo số cho PM như kết quả kiểm thử |
| **holdout** | Chạy **1 lần** với code đã khoá; chấm theo rubric | Xem trước khi khoá code; sửa code rồi chạy lại trên chính nó |
| **burned** (holdout đã dùng) | Trở thành dev cho vòng sau | Dùng lại làm holdout |

**Phân vai hiện tại** (ghi trong `data/_usage.md`, cập nhật sau mỗi lần chạy):

| Bộ | Vai | Ghi chú |
|---|---|---|
| `kintai_ja` (công ty 1: phần mềm SaaS; 4 xlsx, 3 request) | dev | Đã dùng cho M2, M3; request_03 đã dùng ở 5b/5c |
| `sales` (công ty 2: thiết bị an ninh / tổng đài; 6 xlsx, email) | holdout 1 | Parser đã chấm ở bước 3, nhưng M2/M3/M4 chưa chạy |
| `hr` (5 xlsx, không phải sale) | holdout 2 (tái dùng sang domain khác) | Chưa chạy gì ngoài parser |
| `usedpc_en` (công ty 3: PC cũ; 8 xlsx) | holdout 3 (công ty mới + tiếng Anh) | Tiếng Anh; parser và 5/5b đã chạy, M2/M3 chưa |
| Bộ mới do agent mù tạo | holdout dự phòng | Khi các holdout trên đã dùng hết (mục 6) |

## 3. Vòng làm việc

```
dev:      chạy → xem lỗi → sửa (theo luật mục 4) → chạy lại trên dev → lặp
                                                            │ khi dev đạt ngân sách lỗi, hoặc hết lỗi chung để sửa
                                                            ▼
khoá:     commit, ghi hash vào sổ; rubric holdout viết TRƯỚC, bởi agent khác, cất riêng
                                                            ▼
holdout:  chạy 1 lần → agent chấm theo rubric → báo cáo (số dev và số holdout để riêng)
                                                            ▼
sau đó:   holdout thành burned (dev). Sửa gì thì chỉ được đo lại trên holdout KẾ TIẾP
```

**Luật dừng:**
- Khi dev đã nằm trong ngân sách lỗi thì **dừng sửa**, đi sang holdout.
- Khi lỗi còn lại không có cách sửa chung thì **gắn cờ**, không sửa (theo nguyên tắc "không đuổi lỗi nhỏ").

## 4. Luật cho mỗi lần sửa code

Một lần sửa chỉ được nhận khi qua **đủ 4 câu hỏi**. Mỗi lần sửa ghi 1 dòng vào báo cáo của bước.

1. **Viết được mà không cần tên file, tên sheet, mã hay từ nghiệp vụ nào?** Ví dụ đạt: "key lặp nhưng duy nhất khi ghép với cột khác". Ví dụ không đạt: "SV-INIT có nhiều band".
2. **Lỗi xuất hiện ở ≥ 2 file khác nhau, hoặc là lỗi thiết kế / lỗi prompt rõ ràng?** Ví dụ lỗi thiết kế: prompt tự bảo bỏ header. Lỗi chỉ thấy ở 1 file thì **gắn cờ**, chưa sửa, và ghi vào danh sách chờ. Khi gặp lại ở file khác mới sửa.
3. **Có đụng tới ngưỡng không?**
   - Ngưỡng là hằng số đặt **trước**, kèm lý do không dựa vào dữ liệu đang đo.
   - Không đổi ngưỡng để một case đạt.
   - Muốn đổi ngưỡng thì phải đo trên ≥ 2 bộ, và báo cả số tốt lên lẫn số xấu đi.
4. **Có che lỗi khác không?** Ví dụ "record được giải thích nếu có master trùng giá" có thể che giá cũ. Sửa kiểu này phải đi kèm một cờ hoặc một ghi chú hạn chế.

Từ của nghiệp vụ chỉ được nằm trong `config/<domain>/`, không nằm trong code.

## 5. Ngân sách lỗi (đề xuất, cần duyệt)

Ngân sách chỉ đo trên **holdout**. Mỗi mục được chấm là một "điểm chấm", liệt kê trong rubric.

| Chỉ số | Nghĩa | Ngân sách đề xuất |
|---|---|---|
| **Sai mà không có cờ** | Hệ thống đưa ra kết quả sai mà không báo | **≤ 5%** số điểm chấm. Đây là chỉ số quan trọng nhất |
| Sai nhưng có cờ | Sai, nhưng cờ hoặc `uncertain` báo cho người xem | ≤ 20%: chấp nhận được, chỉ tốn công admin |
| Cờ thừa | Cờ trỏ vào chỗ không có vấn đề | ≤ 25% số cờ |
| Bỏ sót | Thứ cần tìm mà hệ thống không tìm thấy (quy tắc, liên kết, mục giá) | ≤ 20% |
| Số tiền tính bằng code | Phép tính trên giá đã chọn | 0 sai: phần này là code tất định, phải đúng |

- **Chưa có số đo, nên các con số trên là phỏng đoán.** Sau holdout 1, các con số này được xem lại **một lần** rồi giữ cố định cho các holdout sau.
- **Khi holdout vượt ngân sách,** báo đúng như vậy. Sửa nếu có cách sửa chung, rồi đo trên holdout kế tiếp, không đo lại trên holdout vừa vượt.

## 6. Chấm điểm

- **Người viết rubric và người chấm** là agent riêng: không viết code, chỉ đọc đáp án (`data/_answer_key/`) và đầu ra.
- **Thời điểm:** rubric viết **trước khi chạy** và được commit, để không chỉnh rubric sau khi đã thấy kết quả.
- **Nội dung rubric:** danh sách điểm chấm và cách tính mỗi chỉ số ở mục 5.
- **So model:** người chấm không biết đầu ra là của model nào.
- **Trong lúc phát triển,** người viết code **không mở** `data/_answer_key/`. Code không bao giờ đọc thư mục đó (đã kiểm bằng grep).

**Khi hết holdout:** một agent mù tạo bộ dữ liệu mới theo đặc tả, không nhìn code và không nhìn dữ liệu cũ.
- Đặc tả gồm: loại file, các bẫy chung cần có (ô gộp, bảng cạnh nhau, ghi chú ※ / NB, giá cũ bị gạch, sheet ẩn, khoá ghép, giá viết bằng chữ, ngày hết hạn…).
- Agent đó viết đáp án kèm theo.

## 7. Kiểm tự động trước mỗi commit

`bench/check_no_overfit.py` (sẽ viết):

1. **Từ của dữ liệu lọt vào code.**
   - Gom mọi chuỗi ≥ 4 ký tự xuất hiện trong ô của `data/raw/` (mã, tên sheet, tiêu đề cột, tên khách).
   - Tìm chúng trong `store/`, `ingest/`, `agent/`, `llm/`, loại trừ docstring ví dụ lệnh.
   - Thấy thì báo lỗi.
2. **Có code đọc `_answer_key`** thì báo lỗi.
3. **Ngưỡng mới không có lý do.** Hằng số mới trong `store/` mà không có comment giải thích thì cảnh báo.

## 8. Áp vào việc đang làm

1. Đánh dấu M2 và M3 hiện tại là **số dev**.
   - `reports/m2_classify_try1.md`, `reports/m3_link_try1.md`: thêm dòng "đo trên dev, không phải kết quả kiểm thử".
2. Các lần sửa M3 đã làm, xét lại theo luật mục 4:
   - `ADJACENT_ROWS = 3` và "sheet chỉ có meta thì áp cho file": mới thấy ở 1 bộ → **giữ, nhưng đánh dấu chờ xác nhận ở holdout**.
   - "Record được giải thích bằng master trùng giá": thêm ghi chú hạn chế (đã có trong báo cáo M3).
3. **Holdout 1 (`sales`):**
   - khoá code;
   - agent viết rubric từ `sales.md`;
   - chạy M1–M3 một lần;
   - agent chấm;
   - báo cáo theo mục 5.
4. **M4** phát triển trên kintai (dev), đo trên email 北斗物流 cùng xlsx sales. Phần báo giá này vẫn mù, vì M4 chưa chạy trên nó.
5. **M6 (tái dùng):** đo trên `hr` (holdout 2).
