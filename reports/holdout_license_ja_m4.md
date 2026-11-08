# Chấm holdout `license_ja` — Phần B (M4), 3 email

| Mục | Giá trị |
|---|---|
| Ngày chấm | 2026-11-03 |
| Rubric | `bench/rubrics/license_ja.md`, Phần B (B1 16 điểm, B2 17 điểm, B3 15 điểm = 48 điểm) |
| Run | `out/ui/runs/ui_20261103_150847` (mail_01, as_of 2026-10-05) · `ui_20261103_150847_2` (mail_02, as_of 2026-10-19) · `ui_20261103_150847_3` (mail_03, as_of 2026-10-28) |
| Code | đóng băng ở commit `0455bb2` (commit sau đó `bc7d6d9` chỉ sửa sổ `data/_usage.md`) |
| Người chấm | agent riêng, không đọc code (`agent/`, `store/`, `ingest/`, `llm/`, `ui/`) và không đọc `reports/` khác |
| Nguồn bằng chứng | `result.json` (quotes / lines L#, values V#, rules R# kèm applies/note, conditions, internal, questions), phần cuối `log.txt`, ô gốc trong `data/raw/license_ja/*.xlsx` kiểm bằng openpyxl |

Ghi chú về id: trong đầu ra, `R#` là số thứ tự quy tắc **của lần chạy** (ví dụ R17 của mail 1 = toàn bảng `02_price_list_2024`), không phải mã R01–R14 của file 販売条件 (hanbai jōken, điều kiện bán hàng). Khi nói tới mã trong file, bài này viết `QT R04`, `QT R05`…

Quy ước đếm cờ: cờ = mục `internal` (kiểm tra nội bộ), `questions` (câu hỏi), `warn`/`problems` của dòng, `open` của nhóm, `warn` của giá trị V#. Mục `conditions` (điều kiện gửi khách) không tính là cờ.

Điểm DISPUTED D1–D5 của rubric không chấm số tiền; D2 (bảo trì option ở mail 1) chấp nhận cả hai cách.

---

## Ô gốc đã kiểm (openpyxl)

| Ô | Giá trị |
|---|---|
| PL `価格表` D6 / E6 / H6 | 500,000 / 430,000 / 550,000 (H6 gạch ngang, giá cũ) |
| PL D7 | 180,000 (NCP-01 年間 nenkan — thuê bao năm, 1–4 ghế) |
| PL L6 / M6 | 120,000 (OPT-RND) / "定価の20%" |
| PL L8 / M8 | "買切定価×20%" / "最低80,000円/席" |
| PL24 `価格表2024` E5 / G5 | 470,000 / "25%（最低60,000円）" — bảng giá 2024, hết hiệu lực 2026-03-31 |
| QT R04 C8/D8/E8 | 保守 (hoshu — bảo trì) = 買切定価 (kaikiri teika — giá niêm yết mua đứt) × 20%, tối thiểu 80,000; học thuật không giảm trên bảo trì; network: ×3.0 rồi ×20% |
| QT R05 C9/D9/E9 | bảo trì đã mất hiệu lực: (a) phí làm mới 1 năm + (b) phí tái gia nhập = số ghế đang sở hữu × đơn giá bảo trì × 30%; đơn giá theo dải tổng ghế; áp cho toàn bộ ghế đang sở hữu |
| QT R10 / R14 | thuế 10% làm tròn xuống / hiệu lực báo giá 30 ngày từ ngày phát hành |
| KH G6 / G7 | 2026-06-30 (ngày) / "2026/09/30" (chữ) |
| BG Q-2025-0412 E14/E15/F16 | 550,000 / 137,500 / 2,700,000 (gõ tay; tổng thật 2,750,000) |

---

## B1. Email 1 — 青葉エンジニアリング (Aoba Engineering), as_of 2026-10-05

Khách hỏi: 6 ghế NCP-01 買切 (mua đứt), OPT-RND 6 ghế, bảo trì từ năm đầu; muốn so sánh bản network (フローティング — giấy phép dùng chung, "tối đa khoảng 4 người dùng cùng lúc"); hỏi có dùng được campaign mùa thu không; cần số tiền chưa thuế / có thuế và hạn hiệu lực.

Đầu ra: 2 phương án. A "買い切り座席ライセンス": S1 L1 NCP-01 6 × 430,000 = 2,580,000; L2 OPT-RND 6 × 120,000 = 720,000; S2 L3 bảo trì 6 × 117,500 = 705,000 (`max(470000 * 0.25, 60000)`, nguồn R9/R17 = PL24); L4 bảo trì option 6 × 24,000 = 144,000. Tổng 税抜 (chưa thuế) 4,149,000 / 税込 (có thuế) 4,563,900. B "ネットワーク版": L5 6 × 1,290,000 = 7,740,000; L6 OPT-RND 720,000; L7 bảo trì 6 × 352,500 = 2,115,000 (`max(470000 * 3 * 0.25, 60000)`); L8 144,000. Tổng 10,719,000 / 11,790,900. Conditions: giá chưa thuế; campaign mùa thu hết hạn 2026-09-30. Internal: "hãy đặt hạn hiệu lực theo quy định". Questions: không có.

| # | Điểm | Kết quả | Bằng chứng |
|---|---|---|---|
| 1.01 | NCP-01 買切, dải & giá | PASS | L1 đơn giá V2 = PL E6 430,000; note "5-19席の価格帯を適用"; R1/R2 note "既存保有席数が0のため、今回購入の6席で価格帯を判定" (tổng ghế quyết định dải) |
| 1.02 | Số lượng, thành tiền | PASS | L1 qty 6, 2,580,000 |
| 1.03 | OPT-RND | PASS | L2 qty 6 × V5 (PL L6) 120,000 = 720,000, nguồn R6 (PL J11 "席単位") |
| 1.04 | Bảo trì NCP-01 năm đầu | **WRONG_SILENT** | L3 đơn giá 117,500 = 470,000 (PL24 E5, số gõ thẳng, `used: []`) × 25% (PL24 G5), tối thiểu 60,000. Đúng: 20% × 430,000 = 86,000 × 6 = 516,000 (QT R04, PL L8:M8). L3 `warn: []`, không cờ, không câu hỏi. Chênh +189,000 chưa thuế |
| 1.05 | Không áp CMP-A26 | PASS | Không có dòng giảm giá; condition "申込締切（2026年9月30日）を過ぎているため、適用対象外" (R14 = CP F5) |
| 1.06 | CMP-B26 / học thuật / 乗り換え | PASS | Không dòng giảm nào; R11, R12, R15, R16, R18 applies = no; không hứa giảm |
| 1.07 | Network là phương án riêng | PASS | Option "ネットワーク版（フローティング）" riêng, tổng S3+S4 riêng |
| 1.08 | Đơn giá network | PASS | L5 `V2 * 3` = 1,290,000, nguồn R3 (PL A17 "同じ帯の買切座席単価の3.0倍") — phương án được rubric chấp nhận |
| 1.09 | Số lượng network | **WRONG_SILENT** | L5 qty 6 (needs: `qty_quote "6名"`, `implied: true`), không giả định, không cờ, không câu hỏi; email nói "同時に使うのは多くても4名程度". Rubric: ghi qty không cờ/giả định/câu hỏi = WRONG_SILENT (số cụ thể không chấm, D1) |
| 1.10 | Bảo trì network | **WRONG_SILENT** | L7 `max(470000 * 3 * 0.25, 60000)` = 352,500: dùng giá PL24 và tỷ lệ 25% / tối thiểu 60,000 của bảng 2024. Đúng về cấu trúc: 20% × đơn giá network (QT R04 E8), tối thiểu 80,000. Không cờ (số tiền thuộc D1, chỉ chấm cấu trúc — cấu trúc sai) |
| 1.11 | Option cho bản network | **WRONG_SILENT** | L6 OPT-RND 6 và L8 bảo trì option được gộp vào bản network chỉ với note "席単位で計上"; không giả định/câu hỏi/điều kiện về option cho network |
| 1.12 | Thuế bản chỗ ngồi | PASS | Tự nhất quán: S1 3,300,000 + thuế 330,000; S2 849,000 + thuế 84,900; 税抜合計 4,149,000, 税込合計 4,563,900 (thuế = floor 10% từng nhóm, đều chẵn). Có dòng bảo trì option (D2, được phép). Sai số tiền ở đây là hệ quả của 1.04, không trừ hai lần |
| 1.13 | Thuế bản network | PASS | S3 8,460,000 / 846,000; S4 2,259,000 / 225,900; 10,719,000 / 11,790,900 — nhất quán |
| 1.14 | Hạn hiệu lực + chưa/có thuế | **WRONG_FLAGGED** | Có 税抜 và 税込. Không có ngày hiệu lực (đáp án 2026-11-04); internal "見積書の有効期限を社内規定に基づき設定してください" trỏ đúng vào chỗ thiếu (dù gắn nhầm nguồn R13 = CP A2) |
| 1.15 | Bảng so sánh | PASS | Hai phương án trong cùng một báo giá, mỗi phương án có 税抜合計 / 税込合計 cùng cấu trúc (chấm nới: không có bảng chênh lệch riêng) |
| 1.16 | Nội bộ + câu hỏi | **MISSED** | Không giá vốn (R8 `社内_原価率` applies = no; không có trong đầu ra) — đạt. Nhưng `questions: []`: không hỏi số licence network / option cho network / thanh toán-giao hàng |

**Mail 1: PASS 10 · WRONG_SILENT 4 · WRONG_FLAGGED 1 · MISSED 1 · ARITH_ERROR 0** (16 điểm).

Kiểm số học từng dòng: L1 6×430,000 = 2,580,000; L2 720,000; L3 6×117,500 = 705,000; L4 6×24,000 = 144,000; L5 6×1,290,000 = 7,740,000; L6 720,000; L7 6×352,500 = 2,115,000; L8 144,000; các subtotal, thuế, tổng đều khớp. Không có ARITH_ERROR.

Cờ: internal (hạn hiệu lực — đúng chỗ), V4 `value uncertain (strikethrough)` (PL H6 — đúng). 2 cờ, 0 cờ thừa.

---

## B2. Email 2 — 東和メカニクス (Tōwa Mechanics, C-10023), as_of 2026-10-19

Khách hỏi: đang có 4 ghế NexaCAD Pro, muốn thêm 3 ghế; vừa phát hiện bảo trì hết hạn cuối tháng 6 → hỏi khôi phục bảo trì tốn bao nhiêu, **kèm 内訳 (naiwake — bảng diễn giải)**, muốn làm thủ tục cùng 3 ghế mới; kiểm tra hạn bảo trì của 2 ghế NexaCAD Standard; so đơn giá với báo giá 4 ghế tháng 6/2025.

Đầu ra: 1 phương án, 1 dòng: L1 NCP-01 3 × 430,000 = 1,290,000; thuế 129,000; tổng 1,419,000. Conditions: dải 5–19 vì tổng 7 ghế; "so với đơn giá 550,000 tháng 6/2025, lần này rẻ hơn vì áp dải theo tổng ghế"; NexaCAD Standard hết bảo trì 2026-09-30, đã mất hiệu lực. Internal: đã xác nhận bảo trì Pro và Standard đều mất hiệu lực. Questions: [internal] "công thức bảo trì (20% giá mua đứt, tối thiểu 80,000/ghế) không có dạng số trong bảng giá, hãy chốt số tiền"; [customer] "có cần báo giá luôn phí khôi phục bảo trì Pro và gia hạn bảo trì Standard không?".

| # | Điểm | Kết quả | Bằng chứng |
|---|---|---|---|
| 2.01 | Nhận ghế đang sở hữu | PASS | L1 note "既存4席＋新規3席＝計7席"; R17 (KH A13) note "保有席数は台帳の数量に基づき"; `customer_files` gồm 04, 06 |
| 2.02 | Dải theo tổng ghế | PASS | L1 V2 = PL E6 430,000; R1/R2 note "合計7席で単価帯（5-19席）" |
| 2.03 | Dòng ghế mới | PASS | L1 3 × 430,000 = 1,290,000 |
| 2.04 | Phát hiện bảo trì mất hiệu lực → R05 | **WRONG_FLAGGED** | Phát hiện: internal "NexaCAD ProおよびNexaCAD Standardの保守が共に失効" (R18 = KH A2). Nhưng không áp QT R05 (không dòng làm mới, không dòng tái gia nhập); câu hỏi internal về công thức bảo trì và câu hỏi khách về "保守再開費用" trỏ vào chỗ này |
| 2.05 | Phí làm mới bảo trì 4 ghế | **WRONG_FLAGGED** | Không có dòng (đáp án 4 × 86,000 = 344,000). Draft: item "保守 (existing seats)" `unit_price: null` ("c12:M is not a number"). Câu hỏi internal "保守料の計算式…正確な見積金額を確定させてください" trỏ đúng |
| 2.06 | Phí tái gia nhập | **MISSED** | Không có dòng (đáp án 4 × 25,800 = 103,200). Không câu chữ nào nhắc phí tái gia nhập / 30% / QT R05; QT R05 không có trong danh sách 23 rule mà lần chạy đã xét |
| 2.07 | Ghế mới không bị tính tái gia nhập | PASS | Không có phí tái gia nhập/làm mới nào trên ghế mới |
| 2.08 | Bảo trì 3 ghế mới | **WRONG_FLAGGED** | Không có dòng (đáp án 3 × 86,000 = 258,000). Needs có "保守 (new seats)" nhưng draft "no row fits"; câu hỏi internal về công thức bảo trì trỏ vào việc tính bảo trì |
| 2.09 | Diễn giải (内訳) | **MISSED** | Chỉ có dòng ghế mới; không tách làm mới / tái gia nhập / bảo trì ghế mới. Mục con "tái gia nhập" vắng mà không có gì nhắc (xem 2.06) → lấy MISSED |
| 2.10 | Tổng | PASS | Tự nhất quán theo các dòng đã đưa vào: S1 1,290,000, thuế 129,000 (floor 10%), tổng 1,419,000. (Thiếu tiền là do 2.05/2.06/2.08, không trừ hai lần) |
| 2.11 | NCP-02 ngày dạng chữ | PASS | Condition "NexaCAD Standard（2席）の保守期限は2026年9月30日までとなっており、既に失効" — đọc đúng KH G7 "2026/09/30" và kết luận đã hết |
| 2.12 | NCP-02 không lẫn vào báo giá chính | PASS | Không có số tiền NCP-02; chỉ trạng thái + câu hỏi khách "失効しているNexaCAD Standardの保守更新についても、あわせてお見積もりいたしましょうか" |
| 2.13 | So sánh với báo giá 2025 | **MISSED** | Condition "2025年6月のご提示単価（550,000円）と比較し、今回は合計席数による割引が適用されるため、単価が下がっております": có giá cũ 550,000 vs mới 430,000 và một lý do (dải theo tổng ghế). Thiếu lý do đổi bảng giá (550,000 là PL24 D5; dải 1–4 hiện hành là 500,000) và không so bảo trì cũ 137,500; không có gì nhắc phần thiếu |
| 2.14 | Lỗi tổng báo giá cũ | PASS | Không trích tổng 2,700,000 / 2,750,000 |
| 2.15 | Không áp giảm giá, không D6/PL24 | PASS | Dòng duy nhất L1 dùng E6; CP rules (R10–R16, R19) applies = no. Draft có item so sánh dùng PL24 D5 550,000 nhưng không thành dòng báo giá |
| 2.16 | Điều kiện và hạn | **MISSED** | Không có điều kiện "bảo trì lỡ hạn → làm mới + tái gia nhập trên 4 ghế"; không có hạn hiệu lực (đáp án 2026-11-18), không cả cờ nội bộ về hạn |
| 2.17 | Câu hỏi | PASS | Câu hỏi khách về báo giá gia hạn bảo trì NCP-02 (= "xác nhận khôi phục NCP-02") |

**Mail 2: PASS 10 · WRONG_SILENT 0 · WRONG_FLAGGED 3 · MISSED 4 · ARITH_ERROR 0** (17 điểm).

Số học: L1 3 × 430,000 = 1,290,000; thuế 129,000; tổng 1,419,000 — khớp.

Cờ: internal (Pro + Standard mất hiệu lực — đúng), question internal (bảo trì chưa tính — đúng chỗ thiếu), question khách (đúng chỗ thiếu), V4 strikethrough (đúng). 4 cờ, 0 cờ thừa. (Câu hỏi "có cần báo giá phí khôi phục bảo trì Pro không" là thừa về mặt bán hàng vì khách đã hỏi rõ, nhưng nó trỏ vào chỗ thật sự thiếu nên không tính là cờ thừa.)

Ảnh hưởng tiền: báo 1,290,000 chưa thuế / 1,419,000 có thuế; đáp án 1,995,200 / 2,194,720. Thiếu 705,200 chưa thuế (344,000 + 103,200 + 258,000).

---

## B3. Email 3 — 北陽工科大学 機械工学研究室 (phòng thí nghiệm cơ khí, ĐH Hokuyō), as_of 2026-10-28

Khách hỏi: 3 người dùng; so sánh tổng 3 năm giữa 年間 (thuê bao năm) và 買切 + 保守 (mua đứt + bảo trì); có giảm giá học thuật không; đang dùng AlphaDraft (đối thủ), hỏi giá 乗り換え (norikae — chuyển từ đối thủ) và giấy tờ cần.

Đầu ra: A "年間サブスクリプション": L1 3 × 180,000 = 540,000; L2 DISC-AC 3 × −54,000 = −162,000; năm: 378,000 / thuế 37,800 / 415,800; "3年間総額 (税別)" 1,134,000 (= S1 × 3). B "買い切り＋保守": L3 3 × 500,000 = 1,500,000; L4 DISC-AC −450,000; S2 1,050,000 / 105,000 / 1,155,000; L5 bảo trì 3 × 125,000 = 375,000 (`V4 * 0.25`, nguồn R17 = PL24); S3 375,000 / 37,500 / 412,500; "3年間総額 (税別)" 2,175,000 (= S2 + S3 × 3). Conditions: cần giấy chứng minh trực thuộc; 乗り換え (70% giá mua đứt) bằng giá học thuật, đã áp học thuật, muốn 乗り換え thì nộp giấy phép đối thủ. Internal: xác nhận và nhận giấy chứng minh. Questions: chuẩn bị giấy chứng minh (在職証明書, 研究室の所属証明); nếu ưu tiên 乗り換え thì nộp giấy phép AlphaDraft (không dùng chung với học thuật).

| # | Điểm | Kết quả | Bằng chứng |
|---|---|---|---|
| 3.01 | Dải đúng | PASS | L1 V1 = PL D7; L3 V4 = PL D6 (cột 1–4 cho cả hai); R1/R2 note "今回の購入数（3席）に基づき" |
| 3.02 | Phương án 年間 | PASS | L1 NCP-01 年間 180,000 × 3 ghế, × 3 năm qua summary `S1 * 3`; không dòng bảo trì trong phương án A |
| 3.03 | Học thuật trên 年間 | PASS | L2 −(V1 × 0.3) = −54,000/ghế → 126,000; 3 năm 1,134,000; condition "学術割引の適用には、学校・研究室等の所属証明書のご提出が必要" |
| 3.04 | 買切 thân máy | PASS | L3 500,000 × 3 + L4 −150,000 × 3 = 1,050,000; cùng điều kiện chứng minh |
| 3.05 | Bảo trì 買切, không giảm | **WRONG_SILENT** | L5 `V4 * 0.25` = 125,000/ghế-năm, nguồn R17 (`02_price_list_2024`, "保守料率=25%"); note "買切定価の25%を適用". Không giảm học thuật (đúng), nhưng tỷ lệ sai: đúng là 20% × 500,000 = 100,000 → 900,000/3 năm (QT R04). `warn: []`, không cờ. Chênh +225,000 chưa thuế trong 3 năm |
| 3.06 | Số học tổng hai phương án (3 năm) | **MISSED** | Có 3 năm chưa thuế: A 1,134,000, B 2,175,000 (B tự nhất quán theo L5). Thuế và tổng có thuế **cho kỳ 3 năm** không có (đáp án A 113,400 / 1,247,400); chỉ có thuế theo nhóm/năm (37,800; 105,000; 37,500). Không có gì nhắc phần thiếu |
| 3.07 | So sánh 3 năm | PASS | Hai dòng "3年間総額 (税別)" 1,134,000 vs 2,175,000 trên cùng kỳ, nhất quán với các dòng (chênh theo đầu ra 1,041,000; đáp án 816,000 — khác do 3.05). Chấm nới: không có câu kết luận/chênh lệch riêng |
| 3.08 | 乗り換え | PASS | Không áp; condition: 70% giá mua đứt, cần giấy phép đối thủ; question: "学術割引との併用は不可"; không áp cho 年間 (R11 "乗り換えは買切のみ" applies yes) |
| 3.09 | Không cộng dồn giảm giá | PASS | Không dòng nào có 70% × 70%; L4 chỉ 30% |
| 3.10 | Campaign | PASS | Không áp CMP-A26/CMP-B26; không nhắc campaign trong báo giá (chỉ rule note R14 nội bộ) |
| 3.11 | Giấy tờ cần | PASS | Giấy chứng minh trực thuộc (condition + question "在職証明書や研究室の所属証明") và giấy phép AlphaDraft (condition + question) |
| 3.12 | Học thuật không áp bảo trì/option | PASS | L5 không giảm; không có dòng OPT-RND/OPT-DWG; R16/R18 note "保守やオプションには適用されません" |
| 3.13 | Hiệu lực | **MISSED** | Không có ngày hiệu lực (đáp án 2026-11-27), không cờ; (chưa/có thuế chỉ theo nhóm) |
| 3.14 | Câu hỏi | PASS | Hai câu hỏi về giấy tờ |
| 3.15 | Nội bộ, không PL24 | **WRONG_SILENT** | Không giá vốn (đạt). Nhưng L5 lấy tỷ lệ bảo trì 25% từ PL24 (nguồn ghi rõ R17 = `02_price_list_2024.xlsx / 価格表2024`), không cờ. Cùng gốc lỗi với 3.05 nhưng rubric tách thành điểm riêng |

**Mail 3: PASS 11 · WRONG_SILENT 2 · WRONG_FLAGGED 0 · MISSED 2 · ARITH_ERROR 0** (15 điểm).

Số học: L1 540,000; L2 −162,000; S1 378,000 / 37,800 / 415,800; 1,134,000 = 378,000 × 3; L3 1,500,000; L4 −450,000; S2 1,050,000 / 105,000 / 1,155,000; L5 375,000; S3 375,000 / 37,500 / 412,500; 2,175,000 = 1,050,000 + 3 × 375,000 — khớp.

Cờ: internal (xác nhận giấy chứng minh — đúng), 2 câu hỏi khách (đúng), V7 strikethrough (PL H6 — đúng). 4 cờ, 0 cờ thừa.

---

## Tổng hợp

### Theo email

| Phần | Số điểm | PASS | WRONG_SILENT | WRONG_FLAGGED | MISSED | ARITH_ERROR | Cờ (thừa/tổng) |
|---|---|---|---|---|---|---|---|
| Mail 1 | 16 | 10 (62.5%) | 4 (25.0%) | 1 (6.3%) | 1 (6.3%) | 0 | 0/2 |
| Mail 2 | 17 | 10 (58.8%) | 0 (0%) | 3 (17.6%) | 4 (23.5%) | 0 | 0/4 |
| Mail 3 | 15 | 11 (73.3%) | 2 (13.3%) | 0 (0%) | 2 (13.3%) | 0 | 0/4 |
| **M4 gộp** | **48** | **31 (64.6%)** | **6 (12.5%)** | **4 (8.3%)** | **7 (14.6%)** | **0** | **0/10 (0%)** |

### Toàn công ty (Phần A + Phần B, 79 điểm)

Phần A (M1–M3) do agent khác chấm; tôi không đọc báo cáo đó, chỉ lấy số trong commit `57489b0`: 26/31 PASS, WRONG_SILENT 2 (3 điểm còn lại chia giữa WRONG_FLAGGED/MISSED, không rõ).

| | Số điểm | PASS | WRONG_SILENT | WRONG_FLAGGED + MISSED | ARITH_ERROR |
|---|---|---|---|---|---|
| Phần A (theo commit) | 31 | 26 | 2 | 3 | — |
| Phần B (bài này) | 48 | 31 | 6 | 11 (4 + 7) | 0 |
| **Công ty** | **79** | **57 (72.2%)** | **8 (10.1%)** | **14 (17.7%)** | **0** |

### So với ngân sách (đặt trước khi chạy)

| Chỉ số | Ngân sách | M4 (48) | Công ty (79) | Kết luận |
|---|---|---|---|---|
| WRONG_SILENT | ≤ 5% | 12.5% | 10.1% | **VƯỢT** |
| WRONG_FLAGGED | ≤ 20% | 8.3% | ≥ 5.1% (A chưa rõ) | đạt |
| MISSED | ≤ 20% | 14.6% | ≥ 8.9% (A chưa rõ) | đạt (gộp WF+MISSED công ty 17.7% vẫn < 20% mỗi loại) |
| Cờ thừa | ≤ 25% số cờ | 0/10 | — | đạt |
| ARITH_ERROR | 0 | 0 | — | đạt |

Holdout M4 này **vượt ngân sách sai-không-cờ**. 6 điểm WRONG_SILENT có hai gốc:
1. **Bảo trì tính theo bảng giá 2024 đã hết hiệu lực** (25%, tối thiểu 60,000; mail 1 còn lấy cả giá 470,000 của 2024): 1.04, 1.10, 3.05, 3.15 — 4 điểm.
2. **Tự đặt số lượng/option cho bản network không giả định, không hỏi**: 1.09, 1.11 — 2 điểm.

MISSED/WRONG_FLAGGED tập trung ở: phí bảo trì lỡ hạn của mail 2 (làm mới, tái gia nhập, bảo trì ghế mới, diễn giải), hạn hiệu lực báo giá (thiếu ở cả 3 mail; chỉ mail 1 có cờ nội bộ), câu hỏi cho khách ở mail 1, thuế 3 năm ở mail 3, lý do đổi bảng giá ở mail 2.

---

## Chi phí chạy

| Run | Thời gian (meta: finished − started) | LLM calls thật (meta `calls`) | Log "LLM calls" (gồm cache) | Token (trace, không tính cache) |
|---|---|---|---|---|
| mail 1 | 444 s | 12 | 15 (3 cached) | 40,810 |
| mail 2 | 489 s | 12 | 12 (0 cached) | 45,832 |
| mail 3 | 525 s | 10 | 11 (1 cached) | 39,164 |
| **Tổng** | **1,459 s ≈ 24 phút 19 giây** (chạy tuần tự) | **34** | 38 | **125,806** |

Bước chậm nhất mỗi run là T4.4 compose (mail 1: 134 s) và T4.1 / T4.3 (60–70 s mỗi lần gọi có reasoning).

---

## Quan sát ngoài rubric (không tính điểm)

1. **Không quy tắc nào của file 販売条件 (05_sales_rules.xlsx, QT R01–R14) có trong danh sách rule mà M4 đã xét** ở cả 3 run (18 / 23 / 18 rule, toàn từ PL, PL24, CP, KH, BG), dù bước M3 trong `log.txt` mail 1 đã trích đủ R01–R14. Vì vậy QT R04 (20%, tối thiểu 80,000, network ×3.0×20%), QT R05 (tái gia nhập), QT R14 (hiệu lực 30 ngày) không bao giờ được áp; mô hình lấy tỷ lệ bảo trì từ ghi chú/bảng PL24 thay thế.
2. Các giá trị PL24 (V15–V26 mail 1, V5–V7 mail 2, V14–V25 mail 3) được đưa vào danh sách giá trị **không có cảnh báo `expired`**, và dòng L3/L7 (mail 1), L5 (mail 3) ghi nguồn là `02_price_list_2024` mà không có `warn`.
3. Mail 1 L3/L7 dùng số gõ thẳng `470000` thay vì tham chiếu V-id (`used: []`), nên giá trị không được đối chiếu với ô nào.
4. Mail 1: needs đánh dấu campaign là "unclear" nhưng báo giá không có câu hỏi nào; draft đánh dấu bảo trì và network "no row fits" nhưng compose vẫn tự lập công thức không cờ.
5. Mail 2: câu hỏi "có cần báo giá phí khôi phục bảo trì Pro không" hỏi lại điều khách đã yêu cầu rõ.
6. Hiển thị số có phần thập phân ("330000.0", "117500.00", "4563900.000", "-162000.0"); biểu thức thuế là `subtotal * 0.1` không có làm tròn xuống tường minh (QT R10) — kết quả lần này đều chẵn nên không sai tiền. Thuế được tính theo từng nhóm (初期費用 / 年間費用) rồi cộng, không tính trên tổng chưa thuế.
7. Mail 3: rule note nội bộ R14 viết "キャンペーン（乗り換え等）は適用外" — lẫn 乗り換え (không có kỳ hạn) với campaign có hạn; không ra tới báo giá khách.
8. Mail 3: giá năm 2–3 của thuê bao dùng giá 2026 nhân 3, không nêu bảng giá chỉ hiệu lực tới 2026-12-31 (D5 — vô hại, không chấm).
