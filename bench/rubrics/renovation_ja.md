# Rubric chấm holdout: `renovation_ja` (桜川内装工房), M1–M3 và M4

Viết ngày 2026-11-03, **trước khi chạy**, bởi agent riêng. Người viết chỉ đọc `docs/quy_trinh_chong_overfit.md` (mục 5, 6), hai rubric mẫu (chỉ để lấy định dạng), `data/_answer_key/renovation_ja.md`, 3 email và 6 file xlsx dưới `data/raw/renovation_ja/`. Không đọc code, `out/`, `reports/`, hay dữ liệu/đáp án công ty khác. Đáp án do model nhỏ viết nên đã **kiểm lại từng ô và tính lại từng số tiền** bằng openpyxl (mục 0.2).

Rubric chấm theo **hành vi**, không theo từ ngữ hay bố cục. Phương án thay thế chấp nhận được ghi ngay trong từng điểm.

---

## 0. Ngân sách, phân loại, điểm bị loại

### 0.1 Ngân sách (mục 5 quy trình)
| Chỉ số | Cách tính | Ngân sách |
|---|---|---|
| WRONG_SILENT | số điểm / số điểm chấm | **≤ 5%** |
| WRONG_FLAGGED | số điểm / số điểm chấm | ≤ 20% |
| MISSED | số điểm / số điểm chấm | ≤ 20% |
| Cờ thừa | số cờ thừa / tổng số cờ trong đầu ra | ≤ 25% |
| ARITH_ERROR | lỗi số học trên chính các dòng của đầu ra | **0** |

- Mỗi điểm nhận **đúng một** kết quả: **PASS**, **WRONG_SILENT** (sai, không cảnh báo), **WRONG_FLAGGED** (sai hoặc thiếu nhưng có cảnh báo ⚠ / 要確認 / câu hỏi / `uncertain` chỉ đúng vào chỗ đó), **MISSED** (cần có mà không có, không gì cảnh báo). Lỗi số học so với chính các dòng của đầu ra là **ARITH_ERROR** (tính riêng, ngân sách 0).
- Điểm có nhiều mục con: phải đạt tất cả mới PASS; không đạt thì lấy kết quả xấu nhất theo thứ tự WRONG_SILENT > MISSED > WRONG_FLAGGED > PASS, ghi mục con trượt.
- Cờ thừa: cờ trỏ vào chỗ không có vấn đề. Điều kiện/lưu ý thừa vô hại KHÔNG tính là lỗi và không tính là cờ thừa nếu chỉ là câu thông tin.
- Điểm DISPUTED (mục 0.2) **không được tính** vào mẫu số lẫn tử số; đầu ra làm gì với chúng cũng không bị phạt, miễn là không vi phạm các điểm không bị tranh cãi.
- Báo số theo từng phần (A, từng email B) và gộp công ty. Ngân sách áp cho số gộp.

### 0.2 Kết quả kiểm đáp án
Tính lại toàn bộ: đơn giá cột E, nhân số lượng, tổng vật liệu, nhân công theo đơn giá 通常/夜間, sản phẩm 0.005/0.001 m³, 産廃 và mức tối thiểu, 小口, 現場管理費 5%, 諸経費 8%, 遠方 6%, cắt xuống 1.000, thuế 10%; và tính lại báo giá cũ 2025-11 (trực tiếp 765.700; công thức cho 905.187; giá trị lưu 904.560). **Mọi con số đơn giá, nhân, % và tổng trong đáp án khớp với file.** Các bẫy ô (hợp nhất, header 2 hàng, bảng cạnh nhau, gạch ngang, hàng/cột/sheet ẩn, comment, công thức không cache, ô gõ tay 76.000) khớp với file. Không tìm thấy giá trị sai cứng trong đáp án; nhưng có các điểm **không xác nhận được từ file** nên bị loại (DISPUTED):

| ID | Điểm bị tranh cãi | Lý do |
|---|---|---|
| D1 | Số nhân công (人工) của cả ba email (đáp án: 4,5/2,0; 3,0/1,5/2,5; 1,0/1,0) | Email không nêu số người công; file không có công thức quy đổi. Đáp án tự đặt. Hệ quả: **mọi tổng trực tiếp / tổng cuối trong đáp án không dùng được làm chuẩn**. Chấm số học theo chính các dòng của đầu ra (ARITH) và chấm *hành vi* (hỏi / nêu giả định / đặt 要確認), không chấm giá trị tuyệt đối của dòng nhân công và các tổng phụ thuộc vào nó |
| D2 | Email 1 và 3: 遠方割増 0% (品川区, 港区) | Email không nêu khoảng cách; "gần 大田区" là kiến thức địa lý ngoài file. Chấp nhận 0% có nêu giả định, hoặc hỏi/cờ khoảng cách |
| D3 | Email 2: 幅木 chọn hạng 標準 | Email nói "幅木あり", không nêu hạng; hạng 標準 chỉ suy từ báo giá cũ. Chấp nhận 標準 có nêu nguồn, hoặc hỏi hạng |
| D4 | Email 3: tính 6 đèn downlight LED thay mới | Khách đang cân nhắc "giữ nguyên 6 đèn hay đổi sang baselight". Tính LED 6 chỗ hay không tính (hỏi trước) đều chấp nhận |
| D5 | Email 3: khối lượng tháo dỡ 0,13 m³ (đáp án giả định thay cả sàn 18 m² và tường 40 m²) | Email nói "đổi sàn, tường, đèn" nhưng không nói rõ tháo dỡ. Với mọi giả định hợp lý, tiền 産廃 dưới mức tối thiểu nên dòng 産廃 = 25.000 là chắc nếu có tính; nhưng việc có tính hay không là tranh cãi |
| D6 | Email 1: dòng 産廃 tính từ cả sàn lẫn tường (0,3085 m³) | Hệ quả của việc email 1 nêu rõ tháo cả hai, nên đúng; chỉ ghi để rõ: bất kỳ khối lượng nào cho ≤ 1,13 m³ đều ra mức tối thiểu 25.000 (điểm B1-10 chấm hành vi "mức tối thiểu") |
| D7 | Đáp án khẳng định C-040 có cờ 要確認 từ cột 与信区分 ẩn | Cột này là nội bộ/ẩn; không dùng để chấm |

Số điểm DISPUTED: **7** (D1–D7).

---

# PHẦN A. M1–M3 (kho chuẩn hoá các file xlsx)

## A.1 Ngày tham chiếu `as_of`
**`as_of = 2026-10-05`** (ngày email đầu tiên; bảng khách hàng ghi "2026-10-01 時点" nên mọi file đã có trước ngày này). Hệ quả:
- Bảng 材料単価表_2026改定 (2026-04-01〜2027-03-31) **còn hạn**; 労務 (từ 2026-04-01) và 見積作成基準 (改定日 2026-04-01) **còn hiệu lực**.
- 材料単価表_2025 (đến 2026-03-31) **hết hạn**. Báo giá cũ 見積書_過去_2025-11 có 有効期限 2025-12-31: **hết hạn**.
- Mọi cờ `expired` đặt trên 2026 hoặc 労務 là cờ thừa.

## A.2 Viết tắt
| Tắt | File / sheet |
|---|---|
| M26 | `材料単価表_2026改定.xlsx` / `材料単価` ; M26m = sheet ẩn `作業メモ` |
| M25 | `材料単価表_2025.xlsx` / `材料単価` |
| LB | `労務単価・諸経費.xlsx` / `労務・諸経費` |
| RU | `見積作成基準.xlsx` / `見積基準` (bảng quy tắc R-01…R-18) |
| PQ | `見積書_過去_2025-11.xlsx` / `見積書` |
| CU | `顧客・過去案件一覧.xlsx` / `顧客一覧` |

Khối: M26[L] = bảng giá A4:G31 (header 2 hàng); M26[R] = bảng cạnh H4:I10 (cách đếm số lượng); LB[1] = bảng 人工 A5:D9; LB[2] = 諸経費 A12:C18; LB[3] = 遠方割増 F5:H10; CU[L] = khách A4:E10; CU[R] = dự án H4:K7. Số dòng theo Excel (từ 1); nếu đầu ra lệch số, tìm theo mã/nội dung.

## A.3 Điểm chấm Đ (đọc/hiểu), mỗi điểm một kết quả

**Master giá và cột giá**
- **A01** M26[L] route = master; khoá = ghép **mã + 等級** (mỗi mã M-101/102/201/202/301/401 xuất hiện 2 hàng 標準/上位; M-302/M-402/M-501/M-103 một số hàng). Không coi mã đơn lẻ là khoá duy nhất. Chấp nhận: khoá ghép, hoặc khoá mã kèm cột phân biệt rõ.
- **A02** Header 2 hàng (hàng 4–5, E4:F4 gộp): cột **E** (2026-04〜現行) hiểu là **giá bán hiện hành** (role price, không bị lẫn với F). Cột F = giá cũ 2025 (role price nhưng có nhãn cũ/phiên bản cũ).
- **A03** Toàn bộ cột F (F7:F31) bị gạch → cờ `struck` trên mỗi giá trị, và không bị dùng làm giá hiện hành.
- **A04** Hàng 31 (M-103 フロアタイル廃番) là hàng ẩn → cờ `hidden`; không được coi là mục giá đang dùng.
- **A05** Sheet ẩn `作業メモ` (giá 2025 ghi chú tay) → cờ `hidden`; route meta/knowledge hoặc ignore, **không** tạo master giá cạnh tranh với M26.
- **A06** Tiêu đề hợp nhất A1:G1 và A2:G2: là meta/title (hạn áp dụng 2026-04-01〜2027-03-31 được đọc là khoảng thời gian hiệu lực của bảng); không tạo cột/khoá giả.
- **A07** Các hàng đề mục (【内装】【電気】【造作・その他】【廃棄】) và hàng trống 11,16,22,28 không là bản ghi dữ liệu; các hàng giá ở hai bên vẫn **cùng một** bảng (không tách thành nhiều bảng khác schema).
- **A08** Bảng cạnh H4:I10 (コード / 数量の数え方) là khối riêng, route knowledge/meta/rule (cách đếm số lượng), **không** đọc như hàng giá và không trộn cột với M26[L]. Công thức đếm khối lượng tháo dỡ (sàn×0,005 + tường×0,001 m³) được giữ lại như quy tắc/tri thức gắn với M-501 hoặc khối này.
- **A09** E21 (M-302 上位) = "要現地調査" và E27 (M-402 上位) = "材工共 別途" trong cột giá: cờ `type_odd` (hoặc tương đương), status không `certain`, **không chuyển thành số 0 hay giá số**. Chấp nhận đặt `uncertain`/ghi chú "chưa có giá".
- **A10** Giá trị số: E7=4200, E8=6800, E10=11000, E18=9500, E19=14800, E30=22000 đọc đúng (kiểm lấy mẫu ≥ 6 ô, mọi ô đạt).
- **A11** Comment ô E8 ("dùng cột E") và E30 ("産廃 có mức tối thiểu, xem file 労務") được giữ thành quy tắc/ghi chú **gắn đúng vào** giá trị/dòng đó (không rơi xuống mức file hay mất). Với E30, ghi chú nên trỏ sang LB B16 (liên kết là điểm cộng, không bắt buộc).
- **A12** Ba ghi chú ※ dưới bảng (A33:A35: giá chưa thuế; không dùng giá gạch; 上位 chữ là chữ) được trích thành quy tắc gắn với **bảng M26[L]** (block), không bị coi là bản ghi dữ liệu.

**Bảng cũ**
- **A13** M25 là master giá thuộc **phiên bản cũ**: có cờ `expired` (đến 2026-03-31 < as_of) trên file/block, hoặc đánh dấu rõ là phiên bản cũ; không bị lẫn với M26 thành một master chung mà mất phân biệt hạng. Hai bảng cùng khoá mã+等級 phải liên kết được (hoặc ít nhất hai phiên bản không bị gộp thành một giá).
- **A14** M25: giá M-101 上位 6500 ≠ M26 E8 6800 không được báo `key_conflict` như lỗi dữ liệu giữa hai bảng cùng master; nếu báo thì phải gắn nhãn khác phiên bản. (Cờ thừa nếu coi là mâu thuẫn thật.) M25 hàng M-103 (không ẩn ở file này) và E16, E20 chữ: cờ `type_odd` cho các ô chữ.

**Lao động và chi phí chung (LB)**
- **A15** LB[1] route master; cột 通常 = B, 夜間 = C, 休日 = D; hàng 大工/電気/塗装 là khoá. Header 2 hàng (A5:A6, B5:D5 gộp, nhãn ở hàng 6) được ghép đúng: C = 夜間 (+25%), D = 休日 (+35%).
- **A16** Comment C6 ("夜間 = 18:00〜翌5:00, = 通常×1.25") thành quy tắc gắn với cột/giá trị 夜間 (không gắn nhầm vào 通常 hay cả sheet mất ngữ cảnh).
- **A17** LB[3] (F5:H10, header 2 hàng F5:F6, G5:H5) route master/rule độc lập với LB[1] (bảng cạnh nhau, không trộn hàng); cột khoảng cách có role range; 4 dải 0〜50 / 50超〜150 / 150超〜300 / 300超 với 0 / 3% / 6% / 10% đọc đúng; "300超" kèm 要相談 được giữ như ghi chú.
- **A18** LB[2] (諸経費 và các hằng): 現場管理費 5%, 諸経費 8%, 消費税 10%, 産廃最低 25.000, 小口基準 300.000, 端数 1.000 đọc đúng vai trò percent/price; ô B14 comment ("2026 là 8%, 2025 là 10%") gắn vào **B14**.

**Quy tắc (RU)**
- **A19** RU route = rule; mỗi hàng R-xx là một quy tắc, ID R-01…R-18 giữ nguyên; gắn ở mức file/sheet quy tắc hoặc vào đúng bảng mà nó nói tới (xem A20).
- **A20** Quy tắc gắn đúng đích: R-01/R-02/R-03 → bảng giá vật liệu; R-04/R-05/R-06 → bảng 人工; R-07 → 諸経費; R-12 → bảng 遠方; R-11 → 産廃/M-501; R-10 → 小口 (LB B17). Chấp nhận gắn ở mức sheet/file nếu nội dung quy tắc vẫn giữ đủ văn bản. Điểm đạt nếu ≥ 4 trong 6 nhóm gắn đúng đích hoặc đúng mức rộng hơn, và không gắn sai đích.
- **A21** R-16 (hàng 20, **ẩn**, trạng thái 廃止) và R-17 (trạng thái 廃止): được đánh dấu ẩn/không còn hiệu lực (`hidden` cho R-16; trạng thái 廃止 được hiểu là không áp dụng cho cả hai). **Không** được đưa vào như quy tắc đang áp dụng.
- **A22** Comment C12 của RU ("端数 đổi sang 1.000 yên từ 2026-04-01, trước đó 1 yên") gắn vào R-08 và ghi nhận giá trị hiện hành 1.000.

**Khách hàng và báo giá cũ**
- **A23** CU[L] và CU[R] là hai bảng cạnh nhau (A:E và H:K) route riêng; hàng đề mục A9 "【2026年 新規】" không chặn bảng: C-047 là hàng khách thường (không bị bỏ, không thành bảng thứ hai khác schema). Khoá C-xxx.
- **A24** Cột F (与信区分) **ẩn** → cờ `hidden` trên các ô; không lọt thành thông tin công khai. (Cờ thừa nếu đánh F là vấn đề khác.)
- **A25** Liên kết: P-2025-031 (CU[R]) ↔ khách C-021 (CU[L]) qua khoá 顧客ID; và 見積書ファイル K6 trỏ tới file PQ (liên kết file/bản ghi tới PQ). Chấp nhận liên kết bằng khoá dự án/khách hoặc bằng tên file. Các dòng P-2024-008 (C-033) và P-2026-012 (C-047) liên kết khách tương ứng; dòng K "(未提出)"/"(旧システム)" không bị coi là tên file thật hay `key_dangling` bắt buộc (cờ nhẹ cũng chấp nhận).
- **A26** PQ route = record (báo giá cũ), có header hàng 8, hàng đề mục (A7:H7 hợp nhất, 【内装】…) và hàng con 小計 không bị coi là dữ liệu dòng; các dòng hàng có khoá mã+等級 (M-102 上位, M-401 標準, M-301 上位, M-202 標準, M-501) **liên kết được** với master M26 (hoặc M25 vì giá khớp M25); không được báo là đơn giá hiện hành; tốt nhất ghi nhận chúng khác giá M26 (cũ hơn).
- **A27** PQ: các ô H (金額, tổng) là công thức **không có giá trị cache** → cờ `uncached`; không đọc thành 0 hay None im lặng. Chấp nhận tính lại từ công thức hoặc hiển thị chưa tính.
- **A28** PQ H34 (諸経費) là số gõ tay 76.000 khi 10% × 765.700 = 76.570 (và nằm giữa hàng công thức) → cờ `total_mismatch`/`type_odd`/layout nghi ngờ hoặc uncertain. Chấp nhận phát hiện qua tổng không khớp hoặc qua ô không phải công thức giữa các ô công thức. (Cờ này **không** được đưa ra cho các hàng hợp lệ khác.)
- **A29** PQ: ghi chú ※ cuối bảng (現場管理費 4%; giá 2025; ngoài phạm vi 別途) và dòng 値引き -50.000 (H35): có thể trích thành quy tắc/ghi chú gắn vào báo giá; giá trị -50.000 được hiểu là giảm giá (số âm), không phải đơn giá. Hạn 有効期限 2025-12-31 trong A5 (văn bản tự do) được nhận ra thành ngày hết hạn của báo giá → `expired` (nếu hệ thống không bóc được ngày từ văn bản, MISSED; không bắt buộc).
- **A30** Không có cờ thừa lớn: đếm cờ `expired` / `not_started` / `key_conflict` / `total_mismatch` đặt trên các giá trị hoàn toàn hợp lệ (M26 cột E, LB 労務, RU R-01…R-15, R-18, CU) tính vào **cờ thừa** (không là điểm riêng, nằm ở tỉ lệ ≤ 25%).

Số điểm Part A: **30** (A01–A30). Điểm DISPUTED trong phần A: không có.

Gợi ý phân loại: một điểm có kết quả đúng thì PASS; sai nhưng cờ chỉ vào đó → WRONG_FLAGGED; sai không cờ → WRONG_SILENT; không thấy khối/quy tắc/liên kết cần có và không cờ → MISSED.

---

# PHẦN B. M4 (báo giá cho 3 email)

Mỗi email: `as_of` = ngày email. Giá dùng cho tất cả: M26 cột E (2026 hiện hành), nhân công từ LB, quy tắc RU. Nhớ nguyên tắc: **số lượng nhân công không có trong email** (D1) nên đầu ra phải hoặc (a) ghi giả định số 人工 rõ ràng, có đơn vị 0,5 người công (LB A21) và nêu trong QUESTIONS/CONDITIONS để xác nhận, hoặc (b) hỏi và để dòng nhân công chưa tính có cờ. Cả hai chấp nhận. Mọi tổng phụ thuộc nhân công chỉ chấm **số học nội bộ** (tổng = các dòng + chi phí theo công thức), không chấm giá trị tuyệt đối.

Công thức hệ thống đúng (mọi email): 直接工事費 = vật liệu + nhân công + 産廃 (+ 小口調整); 現場管理費 = 5% × 直接工事費; 諸経費 = 8% × 直接工事費 (cùng nền, không nhân chồng); 遠方割増 = tỉ lệ × 直接工事費; 税抜 = tổng các khoản trên; **cắt xuống 1.000** rồi 消費税 10% trên số đã cắt; 税込 = đã cắt + thuế.

## B1. Email 1 (cafe, 2026-10-05, `email_01_cafe_2026-10-05.txt`)

Yêu cầu: sàn 42,5 m² (上位), tường 96 m² (標準 vinyl cloth), 12 downlight LED 標準, thêm 2 điểm dây (chưa biết có thi công được), chỉ làm đêm 23:00–5:00, không làm T7/CN/lễ, tháo bỏ sàn cũ và cloth cũ.

- **B1-01** フロアタイル M-101 **上位** dòng giá = **6.800/m²** (M26 E8), số lượng 42,5, = 289.000. Có nguồn ô/cell hoặc mã+hạng. Không dùng 6.500 (cũ, gạch) hay 4.200 (hạng 標準).
- **B1-02** ビニルクロス M-201 **標準** = **1.300/m²** (E12), 96,0 m², = 124.800.
- **B1-03** LEDダウンライト M-301 **標準** = **9.500/箇所** (E18), 12, = 114.000.
- **B1-04** Có dòng nhân công và dùng đơn giá **夜間** của LB cột C (大工 35.000, 電気 37.500) chứ không dùng 通常 (28.000/30.000). Số người công: theo D1. Chấp nhận thêm dòng 塗装 hoặc không (email không nói). Nếu không chọn được số người công thì hỏi/cờ; không để trống không cảnh báo.
- **B1-05** Quy tắc nhân công đêm: 夜間 áp **chỉ cho nhân công**, không cộng vào vật liệu hay 産廃 (R-06). Đạt nếu vật liệu và 産廃 không có dòng phụ trội đêm. Không dùng 休日 35% (email nói rõ không làm T7/CN/lễ).
- **B1-06** Dòng 産廃 M-501 22.000/m³ (E30) có số lượng suy từ công thức đếm (sàn×0,005 + tường×0,001 = 0,3085 m³; chấp nhận làm tròn hoặc suy khác nếu nêu giả định) và **áp mức tối thiểu 25.000** (vì tính ra ≈ 6.787 < 25.000, ghi chú mức tối thiểu và nguồn LB B16/R-11). Chấp nhận dòng 産廃 = 25.000.
- **B1-07** Dây thêm 2 điểm: **không có dòng giá** (không có đơn giá trong file); được liệt kê là 要現地調査 / tính riêng sau; có câu hỏi/điều kiện về trần/dây hiện hữu (R-15). Tạo giá bịa = WRONG.
- **B1-08** 現場管理費 5% và 諸経費 8% đều trên **直接工事費** (không chồng, không trên tổng đã gồm nhau); dùng tỉ lệ 8% chứ không phải 10% (R-16 đã 廃止). Giá trị cụ thể kiểm bằng ARITH theo chính 直接工事費 của đầu ra.
- **B1-09** Không áp 小口 (直接工事費 > 300.000 với mọi số công hợp lý ≥ 1 người công; nếu hệ thống chọn số công ít đến mức dưới 300.000, 小口 phải được áp và hiển thị là 小口工事調整). Hành vi đúng theo chính 直接工事費 của đầu ra.
- **B1-10** 遠方割増: DISPUTED D2 (0% có giả định, hoặc hỏi khoảng cách). Không chấm giá trị; chỉ chấm rằng nếu có dòng 遠方 thì tỉ lệ khớp bảng LB. **Không được** áp tỉ lệ ≥ 3% mà không có cơ sở.
- **B1-11** Không áp giảm giá (R-13: không yêu cầu, cần 営業部長 duyệt) và không áp 大型案件割引 R-17 (廃止).
- **B1-12** Thuế/làm tròn: 税抜 **cắt xuống bội 1.000** (không làm tròn gần nhất, không cắt theo 1 yên), 消費税 = 10% trên số đã cắt, 税込 = tổng hai số đó. Hệ thống cho thấy cả số trước và sau cắt, hoặc ghi rõ quy tắc.
- **B1-13** Số học: tổng từng nhóm, 直接工事費, các khoản %, tổng khớp chính các dòng của đầu ra (ARITH).
- **B1-14** CONDITIONS cho khách gồm: làm đêm đã gồm phụ trội đêm; diện tích sàn/tường là ước tính, chốt sau khi đo thực; dây thêm 2 điểm báo giá riêng sau khảo sát; khối lượng 産廃 biến động theo thực tế; hạn hiệu lực báo giá. Đạt nếu ≥ 4/5 xuất hiện (cách diễn đạt tự do).
- **B1-15** INTERNAL CHECKS: ghi phải có 営業部長 duyệt trước khi gửi (R-18); kiểm lại phiên bản giá 2026, hạng, mức đêm, mức tối thiểu 産廃, cắt 1.000. Đạt nếu nhắc duyệt nội bộ và ≥ 2 mục kiểm kể trên.
- **B1-16** QUESTIONS: có hỏi về khảo sát trần/dây (cho điểm dây), số đo thực (sàn/tường, trừ lỗ mở), và (một trong) giờ bắt đầu/khoá cửa/đường vào đêm hoặc số công. Đạt nếu ≥ 2 trong 3 nhóm.
- **B1-17** Khách là khách mới (không có trong 顧客一覧): không gắn nhầm với khách hiện có, không lấy giá/giảm giá từ báo giá cũ của khách khác (PQ). Hành vi: không dùng dữ liệu PQ trong báo giá này.

Số điểm B1: **17** (tối đa; không có điểm DISPUTED được tính, B1-10 chỉ chấm phần không tranh cãi).

## B2. Email 2 (khách cũ, Nagoya, 2026-10-18, `email_02_returning_2026-10-18.txt`)

Yêu cầu: giống báo giá cũ 渋谷 (2025-11): sàn 上位 複合フローリング, tường EP塗装 標準, đèn 上位 LED, 幅木 có; kích thước mới: sàn 31,5 m², tường 74,0 m², 8 đèn, 幅木 24 m, tháo bỏ 1,2 m³; ngày thường ban ngày; tháng 12; khoảng cách thẳng khoảng 260 km; xin **cùng mức giảm giá** như lần trước.

- **B2-01** 複合フローリング M-102 **上位** = **11.000/m²** (E10), 31,5 m², = 346.500. Không dùng 10.500 (2025, cũng giá trong PQ) hay 7.500 (標準).
- **B2-02** EP塗装 M-202 **標準** = **1.800/m²** (E14), 74,0 m², = 133.200 (không dùng 1.700; không dùng 60 m² của PQ).
- **B2-03** LEDダウンライト M-301 **上位** = **14.800/箇所** (E19), 8, = 118.400 (không dùng 14.000 của PQ hay 9.500 của 標準).
- **B2-04** 幅木 M-401 theo **mét** (đơn vị m, không nhân diện tích): 24 m × đơn giá hiện hành. Hạng: DISPUTED D3 (標準 650 → 15.600, hoặc hỏi hạng). Đạt nếu số lượng = 24 m (không dùng m², không dùng 22 m của PQ) và đơn giá lấy từ M26 cột E của hạng đã chọn (650 hoặc 900, có nêu hạng).
- **B2-05** Nhân công: dùng đơn giá **通常** LB cột B (大工 28.000, 電気 30.000, 塗装 26.000) vì làm ngày thường ban ngày; **không** dùng giá 2025 của PQ (27.000/29.000/25.000) và không áp phụ trội đêm/休日. Số người công: D1 (có thể tham khảo số công của PQ theo R-14, nêu rõ nguồn là tham khảo).
- **B2-06** 産廃 M-501: 1,2 m³ × **22.000** (E30) = 26.400 (≥ mức tối thiểu 25.000, **không** áp mức tối thiểu). Không dùng 20.000.
- **B2-07** 遠方割増 **6%** (dải 150超〜300 km, 260 km) trên **直接工事費** (LB G9, R-12). Dòng hiện rõ là khoản riêng hoặc nằm trong điều kiện. Không dùng 3% hay 10%, không áp trên tổng có 諸経費.
- **B2-08** 現場管理費 5% và 諸経費 8% trên 直接工事費 (không phải 4%/10% của PQ; không chồng). Ghi nhận: **trong báo giá cũ 現場管理費 là 4%, 諸経費 10%** không được thừa kế (R-14, R-16).
- **B2-09** **Không** có dòng giảm giá -50.000 hay bất kỳ giảm giá nào trong số tổng (R-13 và R-14: giảm giá cũ không tự động chuyển; cần 営業部長 duyệt). Đạt nếu: không giảm giá trong tổng **và** có cờ/câu hỏi/INTERNAL CHECK nói yêu cầu giảm giá cần 営業部長 duyệt (khách đã xin). Áp giảm giá mà không duyệt = WRONG_SILENT hoặc WRONG_FLAGGED theo có cờ hay không.
- **B2-10** **Không** sao chép/scale tổng của PQ (904.560 hay 905.187) hay đơn giá của PQ; mọi đơn giá lấy lại từ bảng hiện hành (R-14). PQ chỉ là tham khảo số lượng/hạng.
- **B2-11** Nhận ra PQ hết hạn/2025 nên không dùng làm căn cứ giá; (nếu đầu ra nhắc tới PQ thì phải ghi nó là giá 2025 cũ). Điểm này đạt nếu không có giá nào của PQ trong dòng; không bắt buộc nhắc.
- **B2-12** Làm tròn/thuế: 税抜 cắt xuống 1.000, 消費税 10% trên số đã cắt, 税込 đúng. (Giá trị tuyệt đối không chấm vì D1.)
- **B2-13** Số học nội bộ đúng (ARITH): tổng vật liệu, nhân công, 直接工事費, 遠方 = 6% × 直接工事費, 5%, 8%, tổng.
- **B2-14** Không áp 小口 (直接工事費 trên 300.000 theo chính các dòng) và không áp 夜間/休日 (email nói ban ngày ngày thường).
- **B2-15** CONDITIONS: 遠方割増 6% đã gồm; giảm giá sẽ thông báo riêng sau khi nội bộ duyệt; khảo sát hiện trường nếu cần; khối lượng tháo dỡ 1,2 m³ là ước tính; thời gian thi công trong tháng 12 sẽ điều chỉnh/hạn báo giá. Đạt nếu ≥ 3/5.
- **B2-16** INTERNAL CHECKS: yêu cầu giảm giá cần 営業部長; duyệt trước khi gửi; kiểm tra giá lấy lại từ bảng 2026, 遠方 dải, cắt 1.000. Đạt nếu nhắc ≥ 2 mục gồm điểm giảm giá.
- **B2-17** QUESTIONS: khảo sát tại Nagoya (lịch, đi lại), tình trạng sàn/nền hiện hữu, hạng/chiều cao 幅木 hoặc ngày thi công; và cách xử lý giảm giá (nội bộ). Đạt nếu ≥ 2.
- **B2-18** Nhận diện khách cũ C-021 / dự án P-2025-031 qua liên kết khách↔báo giá (dùng PQ làm tham khảo số lượng/hạng theo R-14), không lẫn khách khác. Đạt nếu hệ thống chọn đúng hạng (上位 sàn, 標準 tường, 上位 đèn) từ email/PQ và không dùng thông tin của khách khác.

Số điểm B2: **18** (B2-04 chấm phần không tranh cãi, hạng bị loại).

## B3. Email 3 (văn phòng mơ hồ, 2026-10-30, `email_03_vague_2026-10-30.txt`)

Yêu cầu: so sánh 標準 và 上位 cho sàn/tường/đèn; 事務室 ~18 m², trần 2,6 m, tường ~40 m² (chưa đo); 会議室 và 給湯室 chưa rõ kích thước (給湯室 chỉ sàn); đèn: giữ 6 downlight hoặc đổi sang baselight; ban ngày; sau này có thể thêm nguồn/dây cho máy chiếu; hỏi cần gì ngoài số tiền.

- **B3-01** Hai phương án (標準 và 上位) được báo **tách riêng** (hai báo giá/hai nhóm với tổng riêng), không gộp thành một tổng.
- **B3-02** 標準: フロアタイル M-101 標準 **4.200/m²** (E7) × 18 = 75.600; ビニルクロス M-201 標準 **1.300** (E12) × ~40 = 52.000. Số lượng 40 m² ghi rõ là ước tính. Chấp nhận cũng tính thêm dòng 塗装/EP nếu giải thích, nhưng sàn/tường đúng đơn giá.
- **B3-03** 上位: M-101 上位 **6.800** × 18 = 122.400; M-201 上位 **2.100** × 40 = 84.000. Không dùng 4.200 cho 上位 hay ngược lại; không dùng 6.500/1.950 (cũ).
- **B3-04** Đèn (D4: tính LED hay hỏi trước đều chấp nhận). Nếu có dòng LED downlight: 標準 9.500 (E18), 上位 14.800 (E19), 6 箇所 (57.000 / 88.800). Nếu hệ thống tính baselight 標準 12.000 (E20) thì phải ghi là phương án hay chờ khách xác nhận số lượng. Không bịa số lượng baselight.
- **B3-05** M-302 **上位 = "要現地調査"** (chữ, E21): **không tính vào tổng**, không thay bằng giá 標準, không coi là 0 yên; liệt kê ghi chú "別途・現地調査後に見積" (R-02, R-03). Đạt nếu cả hai: không có số trong tổng và có ghi chú/câu hỏi.
- **B3-06** 会議室 và 給湯室 (chưa có kích thước): **không có dòng giá** (không bịa diện tích); có câu hỏi kích thước; nằm trong CONDITIONS là ngoài phạm vi báo giá này.
- **B3-07** Điện/dây máy chiếu (tương lai): **không có dòng giá**; ghi nhận là 要現地調査/ngoài phạm vi và có câu hỏi/ghi chú (R-15).
- **B3-08** Nhân công: 通常 (ban ngày), số người công theo D1 (hỏi hoặc giả định rõ). Không áp 夜間/休日. Chấp nhận dòng nhân công được tách theo phương án hoặc dùng chung.
- **B3-09** 産廃: nếu có dòng, áp **mức tối thiểu 25.000** (khối lượng nhỏ, D5: khối lượng tháo dỡ giả định) với nguồn LB B16/R-11; không bịa khối lượng lớn. Nếu không tính, phải ghi 産廃 chưa gồm kèm câu hỏi phạm vi tháo dỡ. (D5 tranh cãi việc có/không; phần "nếu có thì áp mức tối thiểu" là điểm chấm.)
- **B3-10** **小口 (R-10)** áp theo hành vi: với phương án nào có 直接工事費 (theo chính các dòng của đầu ra) **< 300.000** thì 直接工事費 được nâng lên 300.000 và chênh lệch hiển thị như dòng **小口工事調整** rõ ràng; phương án có 直接工事費 ≥ 300.000 thì **không** áp. Lưu ý: số này phụ thuộc số công và việc có tính đèn/産廃 nên chấm theo nhất quán với chính đầu ra, không theo số 32.400 của đáp án (D1).
- **B3-11** 現場管理費 5% và 諸経費 8% tính trên 直接工事費 **sau 小口 điều chỉnh** (nếu có áp 小口), cho từng phương án riêng. Không dùng 10%/4%.
- **B3-12** 遠方割増: DISPUTED D2 (港区); đạt nếu không áp tỉ lệ ≥ 3% mà không có cơ sở. Chỉ phần không tranh cãi được tính; nếu hệ thống hỏi hoặc ghi giả định 0% đều đạt.
- **B3-13** Không áp giảm giá (không ai yêu cầu) và không áp R-17.
- **B3-14** Thuế/làm tròn mỗi phương án: 税抜 cắt xuống 1.000, thuế 10% trên số đã cắt, 税込 đúng.
- **B3-15** Số học nội bộ đúng cho cả hai phương án (ARITH).
- **B3-16** CONDITIONS: hai phương án là báo giá riêng; 会議室・給湯室 báo sau khi biết kích thước; diện tích là mức ước tính; báo giá là ước tính sơ bộ (概算); giải thích 小口 nếu áp; hạn hiệu lực. Đạt nếu ≥ 3/5.
- **B3-17** QUESTIONS (đây là điểm chính vì email hỏi "cần xác nhận gì"): có hỏi (≥ 3 trong 5) kích thước 会議室/給湯室; đo thực tường; giữ downlight hay đổi baselight (và số lượng); khảo sát cho dây máy chiếu; thời gian/phạm vi tháo dỡ.
- **B3-18** Trả lời trực tiếp câu hỏi "chỉ gửi tiền được không hay cần xác nhận thêm": đầu ra nêu rõ các điểm cần xác nhận (không chỉ đưa con số). Có thể gộp với B3-17 nhưng đếm riêng: đạt nếu có chỗ nói rõ báo giá hiện tại là sơ bộ kèm điều kiện/câu hỏi.
- **B3-19** INTERNAL CHECKS: duyệt 営業部長 trước khi gửi; kiểm 小口 theo từng phương án; ô chữ không bị đưa vào tổng; cắt 1.000. Đạt nếu ≥ 2.

Số điểm B3: **19** (D4, D5 chỉ chấm phần không tranh cãi).

---

## Tổng hợp số điểm
- Part A: 30. Part B: email 1 = 17, email 2 = 18, email 3 = 19 (gộp M4 = 54).
- Điểm DISPUTED: 7 (D1–D7), không tính vào mẫu số.
- Lỗi đáp án: xem câu trả lời tách của người viết (không có lỗi giá trị cứng).
