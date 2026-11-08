# Step 1: chấm bộ gắn cờ (flagger) theo answer key

Nguồn: `out/flags/kintai_ja.json` (29 cờ), `out/flags/usedpc_en.json` (56 cờ); code `ingest/flags.py`.
Answer key: `data/_answer_key/kintai_ja/answer_key.md`, `data/_answer_key/usedpc_en/answer_key.md`. Các ô đã được kiểm lại trực tiếp bằng openpyxl.
Báo cáo không ghi giá, tổng, mức giảm hay mã đúng.

Quy ước chấm:
- **Bẫy trong tầm** là bẫy nhóm A có thể phát hiện chỉ từ dữ liệu của file. Nguồn gồm bẫy trong key, cộng một số lỗi tìm thấy khi đọc file, đánh dấu *(file)*.
- Bẫy được tính **bắt** khi có ít nhất một cờ phủ ô của nó; tính **một phần** khi cờ chỉ phủ một số ô.
- Cờ được tính **có ích** khi trỏ vào lỗi thật hoặc chỗ admin nên xem. Cờ được tính **nhiễu** khi file không sai hoặc chỗ đó không đáng để admin mất thời gian.

## 1. Kết quả chính

| Dataset | Bẫy trong tầm: bắt / tổng | Cờ có ích / tổng | Bẫy ngoài tầm (key) |
|---|---|---|---|
| kintai_ja | **10 / 12** (83%) | **21 / 29** (72%) | 24 |
| usedpc_en | **22 đủ + 3 một phần / 28** (79% đủ, 89% có chạm) | **42 / 56** (75%) | ≈36 bẫy cấu trúc + các bẫy nghiệp vụ ở mục 3 của key |

Không có cờ nào chỉ sai chỗ theo kiểu "báo lỗi mà file không có gì". Toàn bộ nhiễu thuộc 4 kiểu: parser đọc sai header, chữ "không áp dụng", sheet danh sách dropdown, và cờ lặp trong sheet ẩn cũ.

## 2. kintai_ja

### 2.1 Bẫy trong tầm

| # | Vị trí | Vấn đề | Kết quả |
|---|---|---|---|
| 1 | 料金表 › ライセンス!D4:D6 | Giá cũ bị gạch | Bắt |
| 2 | 料金表 › 旧価格表(2024) | Sheet ẩn chứa giá cũ | Bắt |
| 3 | ハード › ハード一覧!E4:E11 | Cột giá cũ bị gạch | Bắt |
| 4 | ハード › ハード一覧 row 6 | Dòng ẩn: sản phẩm ngừng bán | Bắt |
| 5 | ハード › ハード一覧 row 11 | Dòng ẩn: sản phẩm ngừng bán | Bắt |
| 6 | 料金表 › 初期費用・サービス row 11 *(file)* | Dòng ẩn: dịch vụ đã kết thúc | Bắt |
| 7 | 料金表 › ライセンス!C7 | Chữ "要見積" trong cột giá | Bắt |
| 8 | 料金表 › 初期費用・サービス!D6 | Chữ "要見積" trong cột giá | Bắt |
| 9 | 料金表 › 初期費用・サービス!D15 | Ô giá trỏ sang file khác bằng chữ | Bắt |
| 10 | 料金表 › ライセンス!A9:A13 | Ghi chú ※1–※5 không gắn vào ô nào | Bắt |
| 11 | 料金表 › ライセンス!K8 *(file)* | Chữ thay số trong cột tỷ lệ giảm | **Miss** |
| 12 | 料金表 › オプション・サポート!I4:I5 *(file)* | Giá gói hỗ trợ ghi bằng chữ (một quy tắc %, "要見積") | **Miss** |

Lý do miss:
- **K8**: parser không tìm thấy header của khối J1:L14, nên dòng header J3 bị tính là dữ liệu. Cột K vì thế có 2 chữ so với 4 số, vượt ngưỡng 1:3, nên không cờ nào bật.
- **I4:I5**: bảng hỗ trợ chỉ có 3 dòng, cột I chỉ có 1 số, thấp hơn `MIN_PEERS=3`. Code không biết đây là cột giá vì không đọc nghĩa. Bẫy này nằm ở biên của nhóm A. Đây cũng là chỗ request 03 cần, nên rủi ro im lặng là cao.

### 2.2 Cờ nhiễu (8)

| Cờ | Lý do |
|---|---|
| ハード一覧!E8, E10 (type_odd) | Dấu "―" trong cột giá cũ (đã gạch), nghĩa là "không có giá cũ"; không có rủi ro |
| ハード一覧!L3 (type_odd) | Ô header bảng thuê bị đọc như dữ liệu |
| ハード一覧 K1:N11 (layout) | Header K3 có thật; parser bị nhiễu bởi ghi chú nằm dưới bảng |
| ライセンス J1:L14 (layout) | Như trên: header J3 có thật |
| 旧価格表(2024)!C18 (type_odd) | Lặp lại: sheet ẩn cũ đã được cờ "hidden" |
| 見積書 › 御見積書 A24:H36 (layout) | Phần "tháng" của form báo giá dùng chung header dòng 11; form bình thường |
| 見積書 › テンプレート E34:G36 (layout) | Khối nhãn/giá trị tổng năm đầu; không phải bảng |

Cờ ※1–※5 được tính có ích: ghi chú quy tắc (ví dụ mức tối thiểu của gói) không gắn vào dòng nào, nên người đọc dễ bỏ sót. Tuy vậy 5 cờ cho 1 kiểu lỗi là thừa, nên gộp lại.

### 2.3 Ngoài tầm: 24 bẫy trong mục "Traps" của 3 request

| Loại | Số | Ví dụ |
|---|---|---|
| Quy tắc nghiệp vụ / nghĩa | 12 | Option phải tính cho mọi ID, không thêm mục khách không xin, không thu phí ship hàng thuê |
| Ngày / hiệu lực | 4 | Campaign đã hết hạn nhưng cột trạng thái vẫn ghi "đang chạy" |
| Comment trong ô | 3 | Campaign chưa duyệt, điều kiện loại trừ, cảnh báo tính trùng |
| Tính toán / tổng | 4 | Bậc giảm theo số lượng, mức tối thiểu, tính lại phí hỗ trợ, làm tròn bộ thẻ |
| Liên file | 1 | Đơn giá trong báo giá cũ so với bảng giá hiện hành |

## 3. usedpc_en

### 3.1 Bẫy trong tầm

| # | Vị trí | Vấn đề | Kết quả |
|---|---|---|---|
| 1 | PriceList › Laptops!J18 | Số lưu dạng chữ | Bắt |
| 2 | PriceList › Laptops!I22 | Số gõ tay đè lên cột công thức | **Miss** |
| 3 | PriceList › Laptops row 11 | Dòng ẩn: model ngừng bán còn giá | Bắt |
| 4 | PriceList › Laptops cột K | Cột ẩn chứa giá phiên bản cũ | Bắt |
| 5 | PriceList › Laptops I/J | Cột giá B/C: có nhóm dùng công thức, có nhóm gõ tay | **Một phần** (chỉ I11/J11) |
| 6 | PriceList › Laptops các section | Dòng trống tách các nhóm hãng khỏi header | Bắt (3 cờ layout) |
| 7 | PriceList › Options & Services row 6 | Dòng ẩn và gạch: giá cũ trùng mã | Bắt |
| 8 | PriceList › Options & Services!J5:J11 | Cột giá trộn % và số tiền | Bắt |
| 9 | PriceList › Options & Services!J17:K19 | Chữ trong cột giá giao hàng | **Miss** |
| 10 | PriceList › Promo Oct-Nov!D8 | Công thức khác dạng với cột | Bắt |
| 11 | PriceList › Laptops v2 (old) | Sheet ẩn chứa giá cũ | Bắt |
| 12 | PriceList › Bulk discount!D10 *(file)* | Chữ thay số trong cột tỷ lệ giảm | Bắt |
| 13 | Stock › Stock rows 6, 25, 35 | Dòng đã bán bị ẩn thay vì xóa | Bắt |
| 14 | Stock › Stock!J | % lưu dạng chữ, trộn với số định dạng % | **Miss** |
| 15 | Buyback › Laptops!D25:G25 | Chữ thay số trong cột giá | Bắt |
| 16 | Buyback › Laptops!K5:L12 | Cột khấu trừ trộn số và chữ | **Một phần** (chỉ K12) |
| 17 | Buyback › Laptops!E23:F24 *(file)* | Số gõ tay khác với kết quả công thức của cột | Bắt |
| 18 | Buyback › Jun26 (old) | Sheet ẩn chứa giá cũ | Bắt |
| 19 | Repair › Labour!D9:E9 | Chữ "from …" thay số | **Một phần** (chỉ D9) |
| 20 | Repair › Parts!G18 | Số gõ tay đè lên cột công thức | Bắt |
| 21 | Repair › Parts cột E:F | Cột ẩn mà giá bán phụ thuộc vào | Bắt |
| 22 | Repair › Repair menu!D23:D24 | Số gõ tay trong cột tra cứu | Bắt |
| 23 | Repair › Repair menu!F25 | Công thức tra sang vùng hoặc cột khác | Bắt |
| 24 | QT-0174 › Quote!F20 | Số gõ tay đè lên công thức tra cứu | Bắt |
| 25 | QT-0174 › Quote!F21 | Dòng giảm giá dùng công thức khác dạng | Bắt |
| 26 | QT-0174 › Quote rev1 | Sheet ẩn chứa bản báo giá cũ | Bắt |
| 27 | QT-0174 › margin | Sheet ẩn chứa giá vốn nội bộ | Bắt |
| 28 | QT-0190 › Quote!F18 *(file)* | Dòng giảm giá dùng công thức khác dạng | Bắt |

Lý do miss và bắt một phần:
- **I22**: dòng trống tách nhóm hãng thành khối riêng chỉ có 3 dòng. Cột I của khối đó chỉ có 2 công thức, dưới `MIN_PEERS=3`. Kể cả khi không bị tách, cột I có khoảng 7 số gõ so với 7 công thức, vượt ngưỡng 1:3. Comment trong ô có nói rõ lý do gõ tay, nhưng flagger không đọc comment.
- **J17:K19**: bảng giao hàng chỉ có 3 dòng; cột J có 2 số, cột K có 1 số, đều dưới `MIN_PEERS`. Đây là ô mà request 01 cần đến.
- **Stock!J**: phần lớn ô là chữ "..%", nên cột không phải "mostly numbers". Regex `PLAIN_NUMBER` không nhận dấu %, và 2 số thật định dạng % cũng không bị xem là lạ.
- **K5:L12**: cột L có 4 chữ so với 4 số, vượt ngưỡng 1:3. Header K4 lại bị tính là dữ liệu.
- **E9**: dòng phụ ngay dưới bảng (row 11, có chữ đơn vị) được nhập vào khối, nên cột E có 2 chữ so với 4 số và không đạt ngưỡng.
- **I/J nhóm Dell/Apple**: cả nhóm đều gõ tay nên trong khối riêng không có ô nào lạ. Cờ chỉ bắt được dòng ẩn trong nhóm Lenovo.

### 3.2 Cờ nhiễu (14)

| Cờ | Lý do |
|---|---|
| Buyback › Laptops!D5:G5 (type_odd) | Dòng header thứ 2 bị đọc như dữ liệu |
| Buyback › Laptops!K4 (type_odd) | Ô header bị đọc như dữ liệu |
| Buyback › Laptops A1:H25 (layout) | Header 2 dòng có thật; parser bỏ sót |
| Buyback › Laptops J1:M25 (layout) | Header J4 có thật; tiêu đề và ghi chú cùng cột làm parser nhiễu |
| Buyback › Calculator!C13 (type_odd) | Ô nhập Y/N trong form tính; đúng kiểu |
| Buyback › Rules A3:B10 (layout) | Danh sách quy tắc dạng chữ, không phải bảng |
| Template › Terms A3:B9 (layout) | Như trên |
| PriceList › Options & Services!D11 (type_odd) | Dấu "-" nghĩa là không áp dụng cho laptop |
| PriceList › Laptops v2 (old)!E17 (type_odd) | Dấu "-" trong sheet ẩn cũ đã được cờ |
| Stock › PriceRef!D17 (type_odd) | "n/a" nghĩa là grade không bán; không phải lỗi |
| QT-0174 › Quote rev1!E9 (type_odd) | Nhãn dòng tổng trong sheet ẩn đã được cờ |
| PriceList › lists (hidden) | Sheet ẩn chỉ chứa danh sách dropdown; bình thường |
| Template › Lists (hidden) | Như trên |
| Stock › dropdowns (hidden) | Như trên |

Ghi chú: cờ `percent_mixed` ở Bulk discount!C14 được tính có ích nhưng chỉ là tình cờ. Ô này đúng là ô nhập mẫu mà key liệt kê là bẫy, nhưng lý do cờ đưa ra ("% lẫn") không phải lý do thật.

### 3.3 Ngoài tầm (≈36 bẫy cấu trúc, không tính các bẫy nghiệp vụ của request)

| Loại | Số | Ví dụ |
|---|---|---|
| Bố cục (nhiều bảng trên một sheet, merge, bảng phụ, ô nhập mẫu, dòng chữ trong bảng item) | 15 | Bảng phương án bên phải, bảng trade-in dưới phần tổng |
| Ngày dạng chữ / định dạng ngày / TODAY() | 5 | Ngày gõ như chữ lẫn giữa các ngày thật |
| Nhất quán chữ / đơn vị / chính tả | 5 | Cách viết RAM, tên kho, trạng thái, ô qty để trống |
| Quan hệ giữa sheet: bản sao cũ, phạm vi lookup | 6 | Cột "List price" tra vào bản giá cũ; model nằm ngoài vùng lookup |
| Tổng / đếm sai | 2 | COUNTIFS đếm theo dòng; SUBTOTAL |
| Validation / mã không hợp lệ | 2 | Grade ngoài danh sách khiến lookup trả về rỗng (bị IFERROR nuốt) |
| Hết hạn theo ngày | 1 | Bảng promo cũ nằm dưới bảng promo hiện hành |

## 4. Nguyên nhân chung và gợi ý (không đổi phạm vi nhóm A)

1. **Bảng nhỏ và section bị tách** (`MIN_PEERS=3`) là nguồn chính của các miss: I22, J17:K19, I4:I5. Gợi ý: so sánh với cùng cột ở các section khác dưới cùng header; với cột chỉ 1–2 số, vẫn cờ ô chữ khi phần còn lại toàn số.
2. **Header không nhận ra** sinh cả nhiễu (header bị đọc thành dữ liệu) lẫn miss (header làm hỏng tỷ lệ 1:3). Đây là lỗi của parser, không phải của flagger.
3. **Ngưỡng 1:3** bỏ sót các cột trộn nhiều số và chữ (K5:L12, E9). Gợi ý: cờ cả cột "trộn kiểu" thay vì chỉ cờ từng ô lạ.
4. **Số dạng chữ có ký hiệu %** chưa được nhận (Stock!J).
5. **Giảm nhiễu**: bỏ cờ chữ "không áp dụng" ("-", "―", "n/a") hoặc hạ cấp chúng; không cờ type_odd bên trong sheet ẩn đã được cờ; sheet ẩn chỉ chứa danh sách dùng cho validation thì hạ cấp; không cờ layout cho khối văn bản đánh số.
6. **Gộp cờ**: một lỗi hiện đang sinh nhiều cờ (dòng gạch và ẩn ở Options: 6 cờ; cột E gạch: 6 cờ; ※1–※5: 5 cờ). Nên gộp theo dòng/cột để admin đọc nhanh hơn.
