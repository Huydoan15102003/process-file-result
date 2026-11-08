# Bước 3: Đánh giá parser Excel (`ingest/excel.py`) với answer key sales

Phạm vi: chỉ lớp 1. Có 5 file: bảng giá v3.2, template báo giá và 3 báo giá đã điền. Dữ liệu chấm là IR trong `out/ir/` (JSON là nguồn chính; `.md` chỉ dùng để xem rendering).
Cách kiểm tra: đối chiếu IR với file gốc qua openpyxl, từng ô một. Trong lúc chấm không sửa file nào.

## Điểm tổng

| # | Hạng mục | Kết quả |
|---|---|---|
| 0 | Độ trung thực ô (giá trị, công thức, gạch ngang, ẩn, comment, merge, trạng thái sheet) | **1355/1355 ô** khớp file gốc, 0 lệch |
| 1 | Mặt hàng có giá (mã, tên, giá, đơn vị, trạng thái, địa chỉ, block, header path) | **66/66** |
| 2 | Tín hiệu trạng thái (gạch ngang ×3, campaign, cột giá vốn ẩn ×4, sheet ẩn, sheet rỗng) | **7/7** trong JSON. File md **không hiện màu** |
| 3 | Ghi chú ※ có đủ toàn văn / marker liên kết đúng note | **28/28** (26 dòng ※ + 2 comment) / **12/12** |
| 4 | Công thức giữ nguyên / tham chiếu chéo sheet / cờ cache đúng | **194/194** / **26/26** / **139/194** (55 ô có kết quả `""` bị gắn nhầm `uncached`) |
| 5 | Số viết dạng chữ (giữ giá trị gốc, có `number_hint` khi hợp lý) | **5/5** |
| 6a | Báo giá: giá trị dòng hàng và dòng tổng | **26/26** dòng hàng, **15/15** giá trị tổng |
| 6b | Báo giá: cấu trúc (header của bảng chính / dòng tổng có kind=total / row kind đúng) | **0/4**, **0/20**, **25/104** |
| 7 | Bẫy liên quan xlsx: còn bằng chứng / mất bằng chứng | **34/34 còn**, **0 mất** (4 bẫy không phải việc của parser) |

**Kết luận:** việc giữ dữ liệu gần như hoàn hảo. Cấu trúc bảng tốt ở bảng giá (header path 10/10 block) nhưng **yếu ở báo giá kiểu 方眼紙**: không nhận ra header, không nhận ra dòng tổng, và dòng trống bị coi là data.

## Lỗi theo nhóm chung (xếp theo mức ảnh hưởng)

| ID | Nhóm lỗi (chung) | Nơi xảy ra | Gợi ý sửa |
|---|---|---|---|
| F1 | **Block mở đầu bằng một dòng có số (banner tổng tiền) ngay trên header, không có dòng trống ngăn → mất header.** Vòng dò header dừng ngay ở dòng đầu (vì có số). Dòng header thật bị gán `kind=data`, `columns` rỗng | Block `見積書 B17:AJ44` ở cả 4 file: I17 là công thức, header thật nằm ở dòng 19 | Dò ứng viên header trong N dòng đầu: dòng toàn chữ mà các dòng dưới nó có số. Hoặc cắt block ở chỗ mẫu cột bị chiếm thay đổi |
| F2 | **Nhãn tổng có khoảng trắng bên trong, hoặc nằm ngoài danh sách từ khóa, không được nhận là total** | Z40 `小　計`, Z44 `合　計` (khoảng trắng toàn góc), Z41 `出精値引`, Z42 `課税対象額`, Z43 `消費税（10%）` (4 file). Ngoài ra IP-PBX F38 `セット特価` và 防犯カメラ F36 `パック価格` (dòng tóm tắt dưới 小計) | NFKC rồi bỏ khoảng trắng trước khi so khớp. Thêm kind `summary` cho dòng ở cuối bảng chỉ có nhãn và một số ở cột tiền |
| F3 | **Công thức có kết quả là chuỗi rỗng bị coi là "chưa cache" và coi là có số.** Ô có `<v></v>` (t="str") được đọc thành None nên `uncached=True`. `_is_numeric` coi mọi công thức là số, nên dòng trống thành `data`. Dòng section/note nằm cùng hàng cũng bị gán sai | Dòng trống: AE29:AE39 (さくら), AE34:AE39 (大和), AE24:AE39 (北斗), AE20:AE39 (テンプレート), tổng 55 ô và 53 dòng. Bị gán `data`: 大和 dòng 27 `【工事費】` (đúng là section), 北斗 dòng 23 `※月額…` (đúng là note). Template dòng 41 `出精値引` thành section | Phân biệt "không có `<v>`" với "`<v>` rỗng". Coi công thức có kết quả `""` là ô trống khi xếp loại dòng. File md đang hiện `⟨=IF(...)⟩` thay vì để trống |
| F4 | **Bảng bị dòng trống chia thành nhiều block → các nhóm sau mất header.** Dòng tổng cuối đứng riêng thì bị gán `title` | 拠点別内訳: A14:G18 và A20:G26 không có header (header ở dòng 3). F28:G28 `総計` là block title, không phải total | Gộp block liền sau nếu cùng khoảng cột và cùng kiểu dữ liệu với bảng trước, rồi kế thừa header |
| F5 | **Ô gộp dọc chỉ gắn vào dòng đầu**: các dòng còn lại không biết mình thuộc nhãn nào | 拠点別内訳 A4:A11, A14:A17, A20:A25: dòng 5–11, 15–17, 21–25 không có tên 拠点 | Trong `Row.cells`, dòng nằm trong vùng gộp dọc thì trỏ về ô gốc (anchor), ví dụ thêm trường `merged_from` |
| F6 | **Form khóa–giá trị bị đọc thành bảng hoặc bị tách làm hai.** Có thể lấy nhầm giá trị làm header, hoặc tách nhãn khỏi giá trị | 見積書 Y5:AJ6: header là `見積番号` / `MS-2026-…`, tức giá trị bị dùng làm tên cột. 表紙 B7:B10 và D7:D10, B12 và D12:E12 nằm ở 2 block khác nhau do cột C trống. 見積書 X8:AJ15 (địa chỉ công ty) bị gán toàn `section`. Template dòng 6, 10, 11 (chỉ có nhãn) thành `section` | Nhận dạng cặp nhãn→giá trị trên cùng một dòng (cách nhau tối đa 1 cột trống) và xuất ra block `form`/`kv` |
| F7 | **方眼紙: cột được tính theo cột vật lý, không theo trường gộp** | 見積書 B:AJ: md có 35 cột, phần lớn rỗng. Row JSON vẫn đúng vì khóa theo anchor | Suy ra cột logic từ các merge span dùng chung giữa header và thân bảng |
| F8 | **File md không hiện font, màu, fill** (JSON thì có). File md được dùng làm prompt cho LLM nên tín hiệu bị mất ở đó | Campaign 顔認証 H9 (chữ đỏ, đậm, nền FCE4D6). Chữ xám 808080 ở hàng ngừng bán (dòng 8 / 13 / 7). Ô nhập màu vàng FFF2CC (AE41, 保守 E11, 拠点別内訳 G12) | Thêm cờ `bold`, `color=…`, `fill=…` vào `_show` |
| F9 | Lỗi nhỏ | Mất tác giả comment (顔認証 H4 `nakamura`). `※` không số trong ô không được liên kết (保守 D7 `…駆付け※` → H7). `※` nằm giữa ô không được xuất thành Note (顔認証 H8, オプション G8). Ngày viết dạng chữ không có hint (改定履歴 B2:B7, 表紙 D8). Hint của `1,200,000～` mất dấu "trở lên". `columns` không lưu địa chỉ ô header | Tùy chọn |

Không có trong spec nên không tính lỗi: freeze panes (A6), độ rộng cột 2.7, vùng in A1:AK55.

## Chi tiết các mục 2–6

| Mục | Chi tiết |
|---|---|
| 2 | Gạch ngang + chữ xám 808080 ở 顔認証 A8:G8, IP-PBX A13:F13, 防犯カメラ A7:G7. Cột 備考 không gạch, chữ đỏ C00000, đúng với answer key. Campaign H9 có chữ đỏ, đậm, nền và liên kết ※3. `col_hidden`: 顔認証 I, J; IP-PBX H; 防犯カメラ I. `旧単価(v2)` có `state=hidden`. Sheet2 có 0 ô, 0 block |
| 3 | Marker: 顔認証 H9/H10/H12/H16 → A24/A23/A22/A25. IP-PBX G9/G14/G15/G19/G21 → A27/A24/A24/A25/A26. 防犯カメラ H12/H14/H17 → A23/A24/A24. ※3 của 防犯カメラ không có ô nào tham chiếu, đúng |
| 4 | Công thức tham chiếu chéo sheet: 顔認証 F7:F20 (`表紙!$D$12`), E35:E36. IP-PBX E35:E36. 防犯カメラ E33:E34. 保守 F18:F22. 北斗 Z20:Z22 (`'拠点別内訳'!G..`). Giá trị cache khớp hoàn toàn |
| 5 | IP-PBX E9 `1,200,000～` → 1200000. 防犯カメラ E12 `220,000` → 220000. `実費`, `要相談`, `現調後見積`, `要相談（目安18%）` giữ nguyên, hint=None (đúng). K-012 E10 = 0.3, định dạng `0%` |
| 6 | Mọi dòng hàng (さくら 9, 大和 14, 北斗 3 + 19 dòng 拠点別内訳) và AE40–AE44 đều đúng giá trị. 3 dòng 小計 của 拠点別内訳 có kind=total. Lỗi cấu trúc xem F1–F6 |

## Phán quyết từng bẫy (chỉ những bẫy chạm tới xlsx)

| Bẫy | Bằng chứng trong IR | Kết luận |
|---|---|---|
| P1 | 顔認証 A26 (toàn văn), オプション E13 = 38000, 改定履歴 C5 | còn |
| P2 | H8 (văn bản), E8 có gạch ngang = 248000 | còn |
| P3 | H9 (văn bản + màu), A24 ※3 liên kết với H9, E9 = 268000 | còn (md không có màu, F8) |
| P4 | G12 `台`, D12, A22 ※1 liên kết với H12 | còn |
| P5 | G21 `最低10IDから ※3` → A26 (answer key ghi "H21", nhưng 備考 thực tế ở cột G) | còn |
| P6 | Header IP-PBX E = `価格（税別）`, không có cột thuế | còn |
| P7 | E9 dạng chữ + hint, G9 ※4 → A27 | còn |
| P8 | E12 dạng chữ + hint, H12 ※1 → A23 | còn |
| P9 | H36 không có công thức, H35 = `=SUM(H30:H34)` | còn (dòng 36 kind=data, F2) |
| P10 | H20, 改定履歴 C7 (v3.2a), 表紙 D7 `v3.2` | còn |
| P11 | H14, D15 `HDD 4TB内蔵（2ベイ）`, A24 | còn |
| P12 | Header E `月額（税込）`, F `税抜（参考）` + công thức, A24 | còn |
| P13 | 保守 H18 | còn |
| P14 | E10 = 0.3, định dạng `0%`, F10 `%` | còn |
| P15 | Sheet `旧単価(v2)` có state=hidden, đủ 9 dòng | còn |
| P16 | 表紙 D12; công thức F tham chiếu `表紙!$D$12`; AE43 ghi thẳng `*0.1` | còn |
| P17 | Cột A của オプション giữ nguyên chuỗi bị cắt, header `区分` | còn |
| G1 | Phía xlsx: オプション E8 = 1800, E13 = 38000 (phía docx nằm ngoài phạm vi) | còn |
| G2 / X9 | Danh sách đầy đủ của 拠点別内訳, trong đó nhóm 東京 (dòng 4–11) không có GW-BR | còn (nhóm 2–3 không có header, F4) |
| X1 | `source` = tên file, 表紙 D7 / D8 | còn (nhãn và giá trị bị tách, F6) |
| X2 | オプション E8 = 1800, さくら Z26 = 1500, 旧単価 C10 = 1500 | còn |
| X3 | 顔認証 A26, 旧単価 C11, オプション E13 | còn |
| X4 | 防犯カメラ E20 = 72000, 改定履歴 C7 | còn |
| X5 | 防犯カメラ dòng 7 có gạch ngang, さくら D20 `CM-D130` | còn |
| X6 | 保守 E18 = 1980, さくら B47 `¥1,815` (toàn văn) | còn |
| X7 | Header path theo từng sheet: 税抜 / 税込, 税別, 定価, 月額（税込） | còn |
| X8 | A24 ※3 → H9 (toàn văn, "5台以上") | còn |
| X10 | 拠点別内訳 A30 (note), 北斗 B47 | còn |
| X11 | さくら AE26 = 168000, `formula=null`, trong khi các ô AE khác là công thức. V26 = 120, Z26 = 1500 | còn |
| X12 | AE43 `=ROUNDDOWN(AE42*0.1,0)` (4 file), 表紙 D12 | còn |
| X13 | AC6 (ngày phát hành), G14 `発行日より30日間`, B47 | còn |
| X17 | `col_hidden` ở cột giá vốn, sheet ẩn | còn |
| Q (北斗) | 拠点別内訳 F25 = 45000 nhập tay (không có công thức), C25 `※仮` | còn |
| X14, X15, X16, G3 | FAX, eml, docx | không phải việc của parser Excel |
