# Báo cáo D4+5: Công thức Excel — số đã đúng chưa, lấy từ đâu

> Chỗ có dòng **[KÉO ẢNH: tên_file]** là nơi dán ảnh cùng tên trong thư mục `reports/d4_images/`.

Ngày 4+5 kiểm từng công thức trong file Excel: số đang lưu có còn đúng không, và nếu sai thì kéo theo những số nào.

**Kết quả:** chọn LibreOffice tính lại rồi so với số đang lưu, kèm lần theo công thức. Công thức hay gặp tính lại đúng 333/333 ô; bắt đủ số cũ 16/16, số gõ đè 1/1, lỗi bị IFERROR che 12/12; chỉ ra 6 ô tổng tính đúng nhưng lấy số từ ô có cờ.

**Còn yếu:** số gõ tay ở ô đầu một cột công thức bị gắn nhầm cờ gõ đè; liên kết sang file khác chỉ được báo, không biết file nguồn đã đổi giá.

## 1. Phạm vi và phương pháp đánh giá

- Mục tiêu: với mỗi ô công thức, trả lời:
  1. Tính lại có ra đúng số không?
  2. Số đang lưu trong file có cũ không, có bị gõ đè lên công thức không, có lỗi bị che không?
  3. Ô là Tổng, Tiểu kế hay Dòng, nếu số ở đây sai thì kéo theo những ô nào, và ô tổng nào vì thế không còn tin được?
- Phạm vi: 14 file Excel, 368 ô công thức (báo giá, hoá đơn, bảng lương, bảng giá thành, bảng tổng hợp). Cờ cho người kiểm được đo thêm trên 23 file khác (có ô lỗi Excel thật, hoặc không có gì cần cờ). Vai trò Tổng / Tiểu kế / Dòng được đo trên 9 file báo giá, hoá đơn, bảng doanh thu.
- Báo cáo tập trung vào công thức hay gặp: trong sheet, sang sheet khác, tên định nghĩa, liên kết sang file khác (333 ô).
- Công cụ thử nghiệm:
  - python-calamine: đọc số đang lưu của từng ô.
  - openpyxl: đọc chữ công thức, tên định nghĩa, liên kết sang file khác, chế độ tính của file.
  - LibreOffice (chạy không giao diện): mở file và tính lại mọi công thức; tính thử INDIRECT để biết ô đích.
  - Đo rồi loại: xlcalculator và formulas (thư viện Python tự tính công thức Excel).

## 2. Kết luận

**Phương án đề xuất:** đọc số đang lưu (calamine) và công thức (openpyxl), cho LibreOffice tính lại cả file, rồi so hai bên và gắn cờ cho người kiểm. Mỗi ô ghi thêm: là Tổng, Tiểu kế hay Dòng; INDIRECT đang lấy ô nào; số sai kéo theo những ô nào. Ô phía sau một ô có cờ được ghi "bị ảnh hưởng từ"; mỗi file có danh sách ô tổng kèm lý do cần xem; danh sách cần xem chỉ gồm ô gốc.

**Vì sao phải tính lại?** Excel lưu kết quả của lần tính cuối; file để chế độ tính tay thì kết quả đó có thể cũ. Ở bảng giá thành công trình C4, tổng 工事原価計 lưu 45.470.800, tính lại ra 46.610.800. Chỉ đọc file thì trả nguyên số cũ ở cả 16 ô mà không có dấu hiệu nào.

**Vì sao lần theo công thức?** Cũng file C4 có 12 ô số cũ, nhưng tất cả bắt nguồn từ một ô: thành tiền 躯体工事!E5 của dòng có số lượng bị sửa. Người kiểm chỉ cần xem ô đó; 11 ô còn lại được ghi là "kéo theo". Đường lan đi qua một ô INDIRECT, nên phải biết ô đích của INDIRECT mới nối được sang sheet tổng hợp.

- Độ chính xác: công thức hay gặp tính lại đúng 333/333 ô (cả bộ 362/363; ô còn lại dùng hàm LAMBDA, LibreOffice chưa hỗ trợ).
- Cờ cho người kiểm: số cũ 16/16, số gõ đè 1/1, ô lỗi 8/8, lỗi bị IFERROR che 12/12, số đổi theo ngày mở file 5/5 (tách riêng, không coi là sai). Có 6 cờ thừa trên 37 file: 1 ở trường hợp hay gặp (mục 4.6), 5 ở trường hợp hiếm (LAMBDA, bảng pivot, mã lỗi Excel khác LibreOffice).
- Lần theo công thức (đo trên 9 file báo giá, hoá đơn, bảng doanh thu): ô nào lấy số từ ô nào đúng 197/197; quan hệ cộng Tổng ← Tiểu kế ← Dòng đúng 101/101. Phần "kéo theo" kiểm trên 2 file có số cũ: C4 có 1 ô gốc và 11/11 ô còn lại nằm trong danh sách kéo theo của nó; B4 có 4 ô số cũ độc lập, không ô nào kéo theo ô nào. Vai trò được xác định từ công thức, không đọc chữ 小計 hay 合計, nên không phụ thuộc ngôn ngữ hay ngành.
- Tổng bị ảnh hưởng: 6 ô tổng tính đúng (số lưu khớp số tính lại) nhưng lấy số từ ô có cờ, trước đây trông như sạch, nay được ghi rõ cần xem vì đâu (mục 4.4). Danh sách cần xem gồm 24 ô gốc thay vì 35 ô có cờ.
- Kiểm bằng cách đổi thử: đổi giá trị từng ô gốc trong một bản sao file rồi cho LibreOffice tính lại. 50/52 ô được liệt kê là bị kéo theo đổi thật; không ô nào đổi mà không được liệt kê. 2 ô còn lại so sánh chữ với số, kết quả luôn đúng nên không đổi.
- Tốc độ: khoảng 1,1 giây mỗi file cho tính lại và đối soát; 0,4 giây mỗi file cho lần theo công thức (trung bình 9 file).
- Hạn chế: số gõ tay ở ô đầu cột công thức bị gắn nhầm cờ gõ đè; liên kết sang file khác tính theo bản sao lưu trong file, không biết file nguồn đã đổi giá.

## 2b. Ngày 5 thêm gì: cùng một sheet, trước và sau

**D4 tìm ô sai. D5 biết mỗi số lấy từ ô nào, sheet nào, nên chỉ ra được tổng nào vì thế không tin được và nên xem ô nào trước.** Lỗi gốc vẫn do phép kiểm của D4 phát hiện; D5 cho biết lỗi đó lan tới đâu.

Mỗi ví dụ là cùng một sheet hai lần: trái là D4 đứng riêng (tính lại + phép kiểm), phải là D4+5 (thêm lần theo công thức). Ô có khung cam là ô D5 làm thay đổi; câu ngắn trong ô nói D5 thêm điều gì.

### Ví dụ 1. Tổng tính đúng nhưng không tin được (bảng lương B2)

1. D4 bắt được ô sai: 残業代 của E005 là số gõ tay 70.000 giữa cột công thức (ô đỏ bên trái).
2. Nhưng các ô tổng ở dòng 合計, như tổng lương 3.051.438, vẫn xanh: tính lại khớp nên trông như đúng.
3. D5 lần theo công thức: các tổng này dùng đúng số gõ tay đó và các ô tra cứu lỗi của dòng E099, nên không tin được (ô cam bên phải).

Chỉ D4:
**[KÉO ẢNH: d45_show_1_d4.png]**
D4+5:
**[KÉO ẢNH: d45_show_1_d45.png]**

### Ví dụ 2. 12 số cũ, chỉ cần xem 1 ô (bảng giá thành C4)

1. D4 bắt được 12 ô số cũ vì file để chế độ tính tay: ô nào cũng đỏ, người kiểm phải xem từng ô.
2. D5 lần theo công thức: mọi số cũ đều bắt nguồn từ một ô, thành tiền 鉄筋 (躯体工事!E5), nơi số lượng bị sửa.
3. Bên phải, ô đó ghi "GỐC", 11 ô còn lại ghi "sai theo 躯体工事!E5". Đường lan đi qua ô INDIRECT, nên phải biết ô đích của INDIRECT mới nối được sang sheet tổng hợp.

Chỉ D4:
**[KÉO ẢNH: d45_show_2_d4.png]**
D4+5:
**[KÉO ẢNH: d45_show_2_d45.png]**

## 3. Xếp hạng phương án

| Hạng | Phương án | Biết số nào sai | Ưu điểm | Hạn chế |
|---|---|---|---|---|
| 1 | Tính lại + phép kiểm + lần theo công thức | Đáp ứng | Bắt đủ số cũ, gõ đè, lỗi bị che; chỉ ra ô gốc và các tổng bị ảnh hưởng | Ô đầu cột bị nhầm là gõ đè; không mở file nguồn của liên kết |
| 2 | Chỉ đọc số đang lưu (calamine + openpyxl) | Không đáp ứng | Đủ công thức 368/368 ô; nhanh | Trả số cũ mà không báo; không thấy số gõ đè |

Loại: xlcalculator (tính đúng 121/353 ô, tra cứu và liên kết sang file khác ra sai hoặc 0 mà không báo), formulas (188/221 ô, không chạy được 2/14 file).

**Số đo** (14 file, 368 ô công thức):

| Kiểm | Chỉ đọc số đang lưu | Đề xuất |
|---|---|---|
| Công thức hay gặp ra đúng số (333 ô) | 321/333 | **333/333** |
| Phát hiện số cũ (16 ô) | 0/16 | **16/16** |
| Phát hiện số gõ đè lên công thức (1 ô) | không thấy | **1/1** |
| Ô lỗi và lỗi bị IFERROR che (20 ô) | thấy 8 ô lỗi, không thấy 12 lỗi bị che | **20/20** |
| Số đổi theo ngày mở file (5 ô) | không biết | **5/5** |
| Ô tổng lấy số từ ô có cờ | không biết (trông như sạch) | **6 ô tổng** |

Ô lỗi và lỗi bị che đo trên bộ 14 file cùng 10 file có ô lỗi Excel thật.

## 4. Các trường hợp ghi nhận

### 4.1 Số cũ: file để chế độ tính tay

Bảng giá thành công trình C4: số lượng ở sheet 躯体工事 được sửa nhưng file chưa tính lại.

| Ô | Số đang lưu | Tính lại | Phương án ghi |
|---|---|---|---|
| 躯体工事!E5 (thành tiền 鉄筋) | 11.400.000 | 12.540.000 | số cũ · kéo theo 11 ô |
| 躯体工事!E8 (合計) | 27.757.000 | 28.897.000 | số cũ · Tổng ← 4 ô |
| 原価管理!D6 (躯体工事, INDIRECT) | 27.757.000 | 28.897.000 | số cũ · INDIRECT → 躯体工事!E8 |
| 原価管理!D8 (工事原価計) | 45.470.800 | 46.610.800 | số cũ · Tiểu kế ← 3 ô |
| 原価管理!D14 (粗利率) | 9,3% | 7,1% | số cũ |

- Nguyên nhân: Excel lưu kết quả của lần tính cuối; file để chế độ tính tay nên sửa một số lượng thì các tổng phía sau đều cũ.
- Kết quả: cả 12 ô được gắn cờ số cũ kèm số tính lại; 11 ô nằm trong danh sách "kéo theo" của ô gốc 躯体工事!E5 (11/11). Sổ hợp đồng bảo hiểm B4 có 4 ô số cũ độc lập, không ô nào kéo theo ô nào.

File gốc, sheet 躯体工事 (số đang lưu):
**[KÉO ẢNH: d45_01_C4_kutai_file_goc.png]**
Đầu ra: ô đỏ là số cũ, dòng nhỏ ghi số tính lại, vai trò của ô và các ô bị kéo theo; E5 là ô gốc:
**[KÉO ẢNH: d45_01_C4_kutai_dau_ra.png]**

File gốc, sheet 原価管理:
**[KÉO ẢNH: d45_02_C4_genka_file_goc.png]**
Đầu ra: các tổng bị kéo theo từ 躯体工事; ô INDIRECT ghi ô đích đang lấy:
**[KÉO ẢNH: d45_02_C4_genka_dau_ra.png]**

### 4.2 Số gõ đè lên cột công thức

Bảng lương B2: ô 残業代 của nhân viên E005 là số gõ tay 70.000, trong khi cả cột là công thức `=ROUND(D/160*1.25*F,0)`; theo công thức phải là 71.484.

- Nguyên nhân: ô không có công thức nên mọi công cụ đọc coi là số thường; chỉ so với các ô cùng cột mới thấy.
- Kết quả: cờ số gõ đè kèm công thức của cột, và "kéo theo 3 ô": 支給額 của E005, 残業代 và 支給額 ở dòng 合計.

### 4.3 Lỗi bị IFERROR che

Cùng bảng lương B2: mã nhân viên E099 không có trong bảng tra, ba ô VLOOKUP bị IFERROR đổi thành 「未登録」 và 0, rồi số 0 đó được cộng vào dòng 合計.

- Nguyên nhân: IFERROR thay lỗi bằng chữ hoặc số thay thế, người đọc không biết bên dưới có lỗi.
- Kết quả: kết quả bằng đúng giá trị thay thế viết trong IFERROR thì gắn cờ; bắt 12/12 ô.

File gốc, sheet 給与計算 (áp dụng cho 4.2 và 4.3):
**[KÉO ẢNH: d45_03_B2_file_goc.png]**
Đầu ra: ô 残業代 của E005 có cờ số gõ đè kèm công thức cột; dòng E099 có cờ lỗi bị IFERROR che; ô cam là tổng tính đúng nhưng lấy số từ ô có cờ:
**[KÉO ẢNH: d45_03_B2_dau_ra.png]**

### 4.4 Tổng tính đúng nhưng không tin được

Các tổng dưới đây tính lại khớp với số đang lưu nên phép so sánh không thấy gì, nhưng phía trước chúng có ô có cờ. Phương án lần theo công thức và ghi lý do ở từng tổng.

| Ô tổng | Giá trị | Cần xem vì |
|---|---|---|
| 合計 · 支給額 (bảng lương B2) | 3.051.438 | số gõ đè ở 残業代 của E005; lỗi bị che ở dòng E099 |
| 合計 · 残業代 (B2) | 467.438 | số gõ đè ở E005; lỗi bị che ở E099 |
| ご請求金額 (hoá đơn điện C2) | 207.046 | 5 đơn giá lấy từ file khác; ô kW hợp đồng có cờ gõ đè |
| 合計（税抜） (điều khoản giá điện A2) | 383.660 | 3 đơn giá lấy từ file khác |

- Kết quả: 6 ô tổng loại này trên 14 file (4 ở B2, 1 ở C2, 1 ở A2); 2 tổng còn lại của B2 (基本給, 役職手当) chỉ bị lỗi bị che.
- Kiểm: đổi thử từng ô gốc rồi tính lại, cả 6 tổng đều đổi theo.

### 4.5 Số đổi theo ngày mở file

Điều khoản giá điện A2: ô chọn bảng giá dùng TODAY() so với ngày áp dụng giá mới; file lưu 「2025年度料金」, tính lại hôm nay ra 「2026年4月改定料金」. File không sai.

- Kết quả: 5 ô (dùng TODAY / NOW hoặc phụ thuộc vào chúng) được tách riêng, không coi là số cũ.

### 4.6 Còn yếu

- **Số đầu cột bị coi là gõ đè.** Hoá đơn tiền điện C2: ô kW hợp đồng (30) là số gõ tay, ngay trên bốn ô công thức =使用量明細!$B2… nên bị gắn cờ gõ đè. Người kiểm bỏ qua được ngay.
- **Liên kết sang file khác.** Cùng file C2: đơn giá lấy từ file bảng giá điện lưu 31,2, file nguồn hiện ghi 32,05. LibreOffice dùng bản sao lưu trong file nên vẫn ra 31,2; phương án gắn cờ mọi ô đọc file khác để người kiểm đối chiếu.

File gốc, sheet 請求書:
**[KÉO ẢNH: d45_04_C2_file_goc.png]**
Đầu ra: ô kW hợp đồng (30) bị gắn nhầm cờ gõ đè; đơn giá có cờ liên kết ngoài; ngày phát hành và hạn thanh toán có cờ theo ngày:
**[KÉO ẢNH: d45_04_C2_dau_ra.png]**

### 4.7 Các trường hợp nhận diện chính xác

- Báo giá biển hiệu (bộ 9 file): cây 合計 ← 税抜合計 ← 製作費 小計 / 施工費 小計 ← các dòng hàng, dựng từ công thức, đúng cả 10 quan hệ cộng.
- Doanh thu quý của quán cà phê (bộ 9 file): ô "doanh thu tháng đã chọn" dùng INDIRECT, phương án ghi đúng ô đích đang lấy là 5月!B7.
- Bảng định mức vật tư B1: công thức chép xuống cả cột (Excel chỉ lưu biểu thức ở ô đầu), phương án trả đủ 40/40 công thức và tính lại đúng cả 40.

## 5b. Phương án chạy thế nào

1. Đọc số đang lưu của từng ô (calamine) và chữ công thức (openpyxl).
2. LibreOffice mở file và tính lại mọi công thức; ô INDIRECT được tính thử để biết ô đích.
3. Phép kiểm gắn cờ cho người kiểm, không sửa số:
   - số đang lưu khác số tính lại: số cũ, kèm số tính lại;
   - số gõ tay nằm giữa các ô cùng công thức: số gõ đè, kèm công thức của cột;
   - kết quả bằng giá trị thay thế trong IFERROR: lỗi bị che;
   - ô dùng TODAY / NOW, ô đọc file khác: cờ riêng.
4. Lần theo công thức: ô là phép cộng thì ghi Tổng hoặc Tiểu kế và cộng từ những ô nào; từ ô gốc của mỗi lỗi, ghi các ô bị kéo theo; mọi ô phía sau ghi "bị ảnh hưởng từ"; mỗi file có danh sách ô tổng kèm lý do cần xem.

Xem từng file trên /days, mục D4+5, tab "Phép kiểm và cờ": sheet gốc bên trái, bên phải là cùng sheet với cờ, vai trò và các ô bị kéo theo ghi ngay dưới từng ô.

## 5c. Tài nguyên và cấu hình chạy

Không cần GPU, LLM hay OCR; mọi bước chạy bằng CPU (Intel Core i5-14400F, 30 GB RAM).

| Bước | Thời gian mỗi file (trung bình) |
|---|---|
| Đọc số đang lưu và công thức | 0,01 giây |
| Tính lại bằng LibreOffice | 0,8 giây |
| Tính lại và đối soát (cả bước 1–3) | 1,1 giây |
| Lần theo công thức, kèm tính thử INDIRECT (trung bình 9 file) | 0,4 giây |

Phiên bản: python-calamine 0.9.1, openpyxl 3.1.5, LibreOffice 26.2.
