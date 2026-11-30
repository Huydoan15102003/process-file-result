# Báo cáo D5: Đồ thị quan hệ giữa ô, bảng và sheet

> Chỗ có dòng **[KÉO ẢNH: tên_file]** là nơi dán ảnh cùng tên trong thư mục `reports/d5_images/`.

Ngày 5 đo việc tìm ra mỗi con số trong file Excel được tính từ những số nào. Biết điều này thì trả lời được câu "số này ở đâu ra?", kiểm tra được số tổng cộng có đúng không, và biết số nào thay đổi khi sửa một ô. Phương án đề xuất dùng lại đúng 4 công cụ của Ngày 3 và Ngày 4, chạy chung một lần. Trên 8 tài liệu thử, phương án tìm đúng mọi quan hệ giữa ô, giữa sheet và trong cây tổng. Chỗ còn yếu là bước máy tự chia bảng (mục 4).

## 1. Phạm vi và phương pháp đánh giá

- Mục tiêu: Kiểm tra phương án có trả lời được bốn câu hỏi sau không:
  1. Mỗi ô có công thức lấy số từ những ô nào? (Ô → Ô)
  2. Bảng nào lấy số từ bảng nào? (Bảng → Bảng)
  3. Sheet nào lấy số từ sheet nào? (Sheet → Sheet)
  4. Ô tổng được cộng từ những tiểu kế nào, tiểu kế được cộng từ những dòng nào? (cây Tổng → Tiểu kế → Dòng)

  Mỗi quan hệ phương án trả về được so với đáp án đã chuẩn bị trước khi chạy, và xếp vào một trong ba loại: Đúng, Thiếu, Thừa.
- Phạm vi: 9 file `.xlsx`, gồm 8 tài liệu văn phòng thường gặp và 1 file bảng giá chung. Mỗi file 1–3 sheet (riêng file doanh thu quý có 4 sheet), mỗi bảng tối đa 10 dòng. Mỗi file minh hoạ 1–2 kiểu lấy số:

  | File | Tài liệu | Kiểu lấy số được minh hoạ |
  |---|---|---|
  | S1 | Báo giá làm biển hiệu | Cây tổng 3 tầng; thuế và phí tính từ tiểu kế |
  | S2 | Báo giá vệ sinh toà nhà | Tra bảng giá ngay trong sheet; bảng giá và bảng chi tiết nằm sát nhau |
  | S3 | Hoá đơn in ấn | Tra bảng giá ở sheet khác |
  | S4 (+ S4s) | Báo giá văn phòng phẩm | Lấy đơn giá từ file bảng giá chung |
  | S5 | Doanh thu quý chuỗi cà phê | Một công thức cộng cùng một ô của 3 sheet tháng; ô chọn tháng (INDIRECT) |
  | S6 | Đơn đặt hàng 2 loại khách | Cùng công thức, khác kết quả vì sheet có ô tỉ lệ riêng |
  | S7 | Ngân sách tổ chức sự kiện | Bảng → bảng trên cùng sheet; ô tự dùng lại chính nó |
  | S8 | Báo cáo chủ nhà cho thuê | Số đi qua 3 sheet nối nhau |

  Toàn bộ có 107 ô công thức và 196 chỗ lấy số từ ô khác. Đáp án có 28 quan hệ bảng → bảng, 9 quan hệ sheet → sheet (tính cả file bảng giá chung), và cây tổng gồm 101 quan hệ cộng giữa 108 ô (16 ô Tổng, 21 ô Tiểu kế, 71 ô Dòng). Có 1 ô dùng INDIRECT; với ô này đáp án ghi thêm **ô thật**, tức ô mà Excel thực sự đọc số khi tính.
- Cách thử nghiệm: Các ngày trước đã cho thấy không công cụ nào chạy một mình đáp ứng được toàn bộ, nên Ngày 5 chỉ so các phương án kết hợp. Mỗi phương án chạy một lần với cài đặt mặc định.
  - Phương án đề xuất: 4 công cụ của Ngày 3 và Ngày 4 (openpyxl 3.1.5, python-calamine 0.9.1, LibreOffice 26.2, ks-xlsx-parser 0.2.1) cộng phần code ghép kết quả (mục 2).
  - Phương án đề xuất nhưng bỏ bước LibreOffice tính INDIRECT, để thấy bước này đóng góp gì.
  - Cách của Ngày 4: dò ô trong công thức bằng mẫu chữ tự viết, thay cho bộ tách công thức của openpyxl.

## 2. Kết luận

**Phương án đề xuất:** Dùng lại 4 công cụ của Ngày 3 và Ngày 4, không thêm công cụ mới:

- openpyxl đọc công thức và tách mỗi công thức ra thành các ô nó dùng. Những cách viết đặc biệt (tên đặt cho ô, nhiều sheet một lúc, ô ở file khác) được đổi về địa chỉ ô thật theo đúng cách Excel hiểu.
- LibreOffice tính xem hàm INDIRECT lấy số từ ô nào.
- ks-xlsx-parser chia sheet thành các bảng, để biết bảng nào lấy số của bảng nào.
- python-calamine đọc giá trị trong ô, để biết ô nào là ô số khi xếp vào cây tổng.

Ngày 3, Ngày 4 và Ngày 5 chạy chung bằng một lệnh. Trên cả 9 file, kết quả khi chạy chung giống hệt khi chạy riêng từng ngày, nên gộp chung không làm mất kết quả của các ngày trước.

**Tại sao cần kết hợp?** Mỗi công cụ lo một phần việc, thiếu phần nào thì câu trả lời tương ứng bị sai. Ví dụ:

- File S5 (doanh thu quý): gõ 「5月」 vào ô B9 thì ô B10 lấy tổng của sheet tháng 5 = 5,540,000. Chữ công thức chỉ có ô B9, không có sheet nào. LibreOffice tính ra ô thật là `5月!B7`; bỏ bước này thì mất quan hệ đó.
- File S6 (đơn đặt hàng): sheet khách thường và sheet đại lý có cùng công thức chiết khấu `=-ROUND(D7*割引率,0)`. Khách thường ra −5,000 (5%), đại lý ra −12,000 (12%), vì sheet đại lý có tên `割引率` riêng chỉ tới ô khác. openpyxl đọc được cả hai loại tên nên phương án lấy đúng; cách của Ngày 4 lấy nhầm 5% cho cả hai.
- File S7 (ngân sách sự kiện): bảng tổng theo nhóm cộng từ bảng chi tiết bên cạnh. Muốn biết "bảng nào lấy số của bảng nào" thì phải biết ranh giới từng bảng; việc này do ks-xlsx-parser làm, như ở Ngày 3.
- File S1 (báo giá): để xếp đúng vào cây tổng, cần biết ô nào trong vùng cộng là ô số; python-calamine đọc giá trị đó.

**Khả năng:** Phương án đề xuất đáp ứng đủ bốn câu hỏi. Bỏ bước LibreOffice thì đáp ứng phần lớn, chỉ thiếu ô chọn tháng. Cách của Ngày 4 thiếu các ô lấy giá từ file khác và lấy nhầm tỉ lệ chiết khấu (mục 3).

**Kết quả của phương án trên 8 file có công thức:**

| | Đúng | Thiếu | Thừa |
|---|---|---|---|
| Ô → Ô | 196 | 0 | 0 |
| Ô thật của INDIRECT | 1 | 0 | 0 |
| Bảng → Bảng (ranh giới bảng lấy theo đáp án) | 28 | 0 | 0 |
| Bảng → Bảng (máy tự chia bảng, như lúc chạy thật) | 11 | 17 | 5 |
| Sheet → Sheet | 9 | 0 | 0 |
| Cây Tổng → Tiểu kế → Dòng | 101 | 0 | 0 |
| Vai trò Tổng / Tiểu kế / Dòng của từng ô | 108 | 0 | – |

Dòng "ranh giới bảng lấy theo đáp án" cho biết việc tìm quan hệ không sai; dòng "máy tự chia bảng" là kết quả khi chạy thật, chỗ sai nằm ở bước chia bảng.

Tốc độ trung bình: 0,40 giây mỗi file cho phần tìm quan hệ; 1,2 giây mỗi file khi chạy chung cả Ngày 3, 4, 5.

**Hạn chế:**

- Chia bảng còn sai khi dòng tổng nằm sát dưới bảng, hoặc khi hai bảng nằm sát nhau (mục 4).
- Ô dùng INDIRECT có thể lấy số từ ô khác khi dữ liệu thay đổi (ví dụ đổi tháng ở ô chọn). Vì vậy các ô này luôn được đánh dấu để người kiểm xem lại.
- Hai cách viết của Excel không được đổi về ô thật: gọi cột theo tên bảng (`Table1[Cột]`) và vùng kết quả của hàm trả nhiều ô (`A1#`).
- Cây tổng chỉ lấy từ công thức cộng (SUM, SUBTOTAL, AGGREGATE, hoặc các ô nối bằng dấu +). Ô tổng gõ tay, hoặc tính bằng phép trừ, nhân, không được xếp vào cây; ví dụ số chuyển khoản cuối của S8 tính bằng phép trừ nên không làm gốc cây.

## 3. Xếp hạng phương án

Cả ba phương án dùng cùng 4 công cụ của Ngày 3 và Ngày 4. Chúng chỉ khác nhau ở cách tìm xem mỗi công thức lấy số từ những ô nào. Điểm là tỉ lệ quan hệ tìm đúng trên tổng số quan hệ của đáp án (ô → ô, ô thật của INDIRECT, bảng → bảng, sheet → sheet); quan hệ trả thừa cũng bị tính là sai. Phần bảng → bảng trong điểm dùng ranh giới bảng của đáp án; khi máy tự chia bảng, cả ba phương án đều chỉ đúng khoảng 11/28 quan hệ giữa các bảng (mục 4).

| Hạng | Phương án | Cách tìm ô nguồn của công thức | Điểm | Làm được | Còn thiếu |
|---|---|---|---|---|---|
| 1 | Phương án Ngày 5 (đề xuất) | openpyxl tách công thức và đổi tên đặt cho ô, file khác, nhiều sheet về ô thật; LibreOffice tính ô mà INDIRECT lấy số | 100% | Đúng hết, không thừa. Dựng được cây tổng | Quan hệ bảng → bảng sai khi ks-xlsx-parser chia bảng sai (11/28, mục 4) |
| 2 | Phương án Ngày 5, bỏ bước LibreOffice | Như hạng 1, nhưng không tính INDIRECT | 99,1% | Như hạng 1, trừ ô chọn tháng. Nhanh hơn: 0,28 so với 0,40 giây mỗi file | Không biết ô chọn tháng (S5) lấy số từ sheet nào: thiếu 1 ô thật và 1 quan hệ bảng → bảng |
| 3 | Cách của Ngày 4 | Đoạn code tự viết của Ngày 4, dò những chữ trông giống địa chỉ ô trong công thức; không tính INDIRECT | 95,7% | Đúng 191/196 chỗ lấy số | Bỏ qua 4 chỗ lấy giá từ file khác (S4); lấy nhầm tỉ lệ chiết khấu của sheet đại lý (S6); thừa 1 chỗ. Ngày 4 không dựng cây tổng |

Chênh lệch giữa hạng 1 và hạng 3 là phần Ngày 5 làm thêm so với Ngày 4. Ngày 4 nay đã dùng cách tìm ô nguồn của Ngày 5 (mục 5b).

**Kết quả chi tiết** (số đúng / số trong đáp án; "+" là số quan hệ thừa; "–" là không đo). Cột bảng → bảng dùng ranh giới bảng của đáp án. Thời gian chạy ở mục 5c.

| Phương án | Ô → ô | Ô thật của INDIRECT | Bảng → bảng | Sheet → sheet | Cây tổng |
|---|---|---|---|---|---|
| Phương án Ngày 5 | 196/196 | 1/1 | 28/28 | 9/9 | 101/101 |
| Phương án Ngày 5, bỏ LibreOffice | 196/196 | 0/1 | 27/28 | 9/9 | 101/101 |
| Cách của Ngày 4 | 191/196 +1 | 0/1 | 26/28 | 8/9 | – |

## 4. Lỗi ghi nhận: số lấy từ ngoài sheet dễ bị bỏ sót hoặc lấy nhầm

Ngày 5 gặp ba vấn đề mới:

1. Số lấy từ ngoài sheet (sheet khác, file khác, qua tên đặt cho ô) được viết theo nhiều cách. Đọc sai một cách là mất hoặc lấy nhầm quan hệ. Phương án đã xử lý được.
2. Với INDIRECT, ô thật không nằm trong công thức, phải tính mới biết. Phương án đã xử lý được nhờ LibreOffice.
3. Quan hệ bảng → bảng sai theo khi chia bảng sai. Vấn đề này còn lại.

**Lỗi chính (vấn đề 1 và 2).** Đây lại là những quan hệ quan trọng nhất, vì số tổng thường lấy từ sheet, bảng hoặc file khác. Bảng dưới so cách của Ngày 4 với phương án đề xuất trên các kiểu viết khó:

| Kiểu viết | Ví dụ | Cách của Ngày 4 | Phương án đề xuất |
|---|---|---|---|
| Sheet có tên riêng trùng chữ với tên của cả file | S6, sheet đại lý: `=-ROUND(D7*割引率,0)` | Lấy nhầm tỉ lệ 5% | Đúng tỉ lệ 12% của sheet đại lý |
| Lấy số từ file khác | S4: `='[1]単価'!$C$2` | Bỏ qua (4 ô) | Đúng, ghi cả tên file `S4s_共通単価表.xlsx` |
| Cộng cùng một ô ở nhiều sheet | S5: `=SUM('4月:6月'!B4)` | Đúng | Đúng, tách đủ 3 sheet |
| Ô chọn tháng (INDIRECT) | S5: `=INDIRECT("'"&B9&"'!B7")` | Chỉ thấy ô B9 | Thấy B9 và ô thật `5月!B7` |

**Nguyên nhân cốt lõi:** Excel cho phép viết một ô nguồn theo nhiều cách: tên sheet có hoặc không có dấu nháy; tên đặt cho ô của cả file hoặc riêng một sheet; một dãy sheet; số thứ tự `[1]` thay cho tên file liên kết. Cách dò bằng mẫu chữ tự viết dễ sót một trong các cách đó. Riêng INDIRECT thì ô thật không nằm trong công thức, chỉ biết khi tính.

**Hướng xử lý (đã áp dụng trong phương án):** tách công thức bằng bộ tách có sẵn của openpyxl rồi đổi từng cách viết về ô thật theo quy tắc của Excel; nhờ LibreOffice tính ô thật của INDIRECT và vẫn đánh dấu các ô này cho người kiểm. Không có quy tắc riêng cho từng file.

File S5: ô chọn tháng. Gõ 「5月」 vào ô B9 thì ô B10 lấy tổng của sheet tháng 5.

File Excel gốc (sheet 四半期集計, tổng hợp quý):
**[KÉO ẢNH: 03_S5_file_goc.png]**
Kết quả của phương án: ô B9 chỉ ghi chữ để chỉ đường, số thật lấy từ ô tổng của sheet tháng 5:
**[KÉO ẢNH: 05_S5_chon_thang.png]**

File S6: cùng công thức, khác kết quả.

File Excel gốc (sheet 特約店, đại lý):
**[KÉO ẢNH: 10_S6_file_goc.png]**
Kết quả của phương án: chiết khấu −12,000 lấy đúng tỉ lệ 12% của sheet đại lý:
**[KÉO ẢNH: 11_S6_ten_rieng.png]**

**Lỗi còn lại của phương án: chia bảng (vấn đề 3).** Khi ks-xlsx-parser tự chia bảng, bảng → bảng đúng 11/28, thiếu 17, thừa 5. Có hai nguyên nhân:

- **Dòng tổng nằm ngay dưới bảng** (nguyên nhân chính, gặp ở S1, S5, S6, S7, S8): đáp án tách dòng tổng ra riêng, ks-xlsx-parser gộp nó vào bảng. Ví dụ S7: bảng tổng theo nhóm (E3:F7) và các dòng tổng ngay dưới (tổng chi phí, dự phòng, tổng ngân sách, E8:F10) bị gộp thành một bảng E3:F10, nên mất quan hệ "dòng tổng cộng từ bảng theo nhóm". Người dùng vẫn biết số đi từ đâu tới đâu, chỉ không thấy bước qua dòng tổng.
- **Hai bảng nằm sát nhau** (S2): bảng đơn giá, bảng chi tiết và dòng tổng nằm liền nhau, không có dòng trống. ks-xlsx-parser gộp cả ba thành một khối `A1:E13`, nên mất quan hệ "bảng chi tiết tra bảng đơn giá". Đây là lỗi chia bảng đã gặp ở Ngày 3.

File Excel gốc S7 (sheet 予算, ngân sách):
**[KÉO ẢNH: 12_S7_file_goc.png]**
Kết quả khi máy tự chia bảng: bảng theo nhóm và dòng tổng thành một bảng E3:F10, 1 quan hệ bị thiếu:
**[KÉO ẢNH: 13_S7_dong_tong.png]**

File Excel gốc S2 (sheet 見積, báo giá):
**[KÉO ẢNH: 08_S2_file_goc.png]**
Kết quả khi máy tự chia bảng: cả sheet thành một bảng A1:E13, 2 quan hệ bị thiếu:
**[KÉO ẢNH: 09_S2_cho_yeu.png]**

**Các trường hợp xử lý chính xác:**

File S1 (báo giá biển hiệu): cây tổng đúng cả 3 tầng. Tổng 381,150 = tiền chưa thuế 346,500 + thuế 34,650; tiền chưa thuế = 2 tiểu kế (212,000 và 103,000) + phí 10% (31,500); mỗi tiểu kế là tổng các dòng hàng. Thuế và phí được nhận ra là tính từ số tổng. Vai trò của từng ô được xác định từ công thức, không dựa vào chữ 小計 hay 合計.

File Excel gốc (sheet 見積書, báo giá):
**[KÉO ẢNH: 01_S1_file_goc.png]**
Kết quả của phương án (cách xem Cây tổng, mỗi tầng có dòng ✓ khớp):
**[KÉO ẢNH: 02_S1_cay_tong.png]**

File S5 (doanh thu quý): doanh thu quý của cửa hàng 本店 = 5,530,000 = tháng 4 + tháng 5 + tháng 6, viết trong một công thức. Phương án tách đủ 3 sheet và cộng lại khớp:
**[KÉO ẢNH: 04_S5_cong_3_sheet.png]**

File S8 (báo cáo chủ nhà): số đi qua 3 sheet, tiền thuê từng phòng → tổng theo toà nhà → báo cáo (chuyển khoản 521,300).

File Excel gốc (sheet オーナー報告, báo cáo chủ nhà):
**[KÉO ẢNH: 06_S8_file_goc.png]**
Kết quả của phương án (cách xem Sheet → Sheet):
**[KÉO ẢNH: 07_S8_sheet_sheet.png]**

Các trường hợp còn lại cũng đúng: tra bảng giá trong cùng sheet (S2), ở sheet khác (S3), ở file khác (S4); bảng tổng theo nhóm cộng từ bảng chi tiết (S7); ô dự phòng tự dùng lại chính nó (S7) vẫn dựng được cây và được đánh dấu ⚠. Xem đủ 12 trường hợp ở tab "Trường hợp tiêu biểu" trên trang `/days`, mục D5.

## 5. Ghi chú về phương pháp đo

- Bộ dữ liệu: 9 file `.xlsx` (8 tài liệu và 1 file bảng giá chung), 107 ô công thức. Bộ được làm gọn để dễ trình bày: mỗi file một hoặc hai kiểu lấy số, số tròn, chỉ dùng các hàm phổ biến (SUM, VLOOKUP, SUMIF, ROUND, INDIRECT). Đáp án được chuẩn bị trước khi chạy: với mỗi ô công thức, ghi các ô nó lấy số và ô thật nếu có INDIRECT; mỗi sheet ghi ranh giới các bảng và các vùng khác (dòng tổng, ô tóm tắt). LibreOffice tính lại 9 file ra đúng số ghi trong đáp án.
- Đáp án bảng → bảng, sheet → sheet và cây tổng được suy ra từ đáp án ô → ô, không sửa tay:
  - bảng → bảng: có ít nhất một ô của bảng này lấy số từ bảng kia. Dòng tổng là một vùng riêng, không thuộc bảng;
  - sheet → sheet: có ít nhất một ô của sheet này lấy số từ sheet kia. File khác được tính như một sheet;
  - cây tổng: ô cha là ô chỉ cộng (SUM hoặc các ô nối bằng dấu +); ô con là các ô có số được cộng vào. Ô chỉ chép lại ô khác (`=X`) không tính là một tầng. Tổng là ô cộng không bị ô cộng nào khác dùng; Tiểu kế là ô cộng bị ô cộng khác dùng; Dòng là các ô còn lại.

  Đáp án và phương án dùng cùng cách hiểu về ô cộng ở trên, nên kết quả 101/101 cho biết phương án đọc đúng công thức và số trong file. Cách hiểu này dựa vào công thức, không dựa vào chữ như 小計 hay 合計, nên dùng được cho mọi ngành. Theo cách hiểu này, một ô cộng hai cột trong cùng một dòng (ví dụ tiền nhận của một phòng = tiền thuê + phí chung ở S8) cũng là Tiểu kế khi nó được cộng tiếp lên tổng.
- Kiểm đáp án trước khi chạy: so đáp án ô → ô với bộ tách công thức của openpyxl. Lệch 1 ô (S6, ô chiết khấu của sheet đại lý), vì bộ tách không tự đổi tên đặt cho ô về ô thật; phương án xử lý trường hợp này. Đáp án không phải sửa.
- Điều kiện đo: mỗi phương án chạy một lần với cài đặt mặc định; mỗi file chạy riêng, giới hạn 6 GB bộ nhớ và 300 giây. Không phương án nào bị lỗi trên file nào.
- Cách chấm ô → ô:
  - không phân biệt cách viết: có hay không có dấu `$`, có hay không có dấu nháy quanh tên sheet;
  - tên đặt cho ô: đúng nếu trả tên đó, hoặc trả ô mà tên đó chỉ tới;
  - công thức cộng một ô ở nhiều sheet: mỗi sheet tính là một quan hệ;
  - so theo ô, không theo cách viết: gộp `A1` và `A2` thành `A1:A2` vẫn đúng. Trả ô nằm ngoài đáp án thì tính là Thừa.
- Cách chấm bảng → bảng: quan hệ ô → ô được xếp vào các bảng theo ranh giới của đáp án, để chỉ đo việc tìm quan hệ. Riêng con số 11/28 dùng bảng do ks-xlsx-parser tự chia: một bảng của ks-xlsx-parser được coi là khớp với bảng của đáp án khi hơn một nửa số ô có dữ liệu nằm trong bảng đó.
- Sửa cách chấm: trước khi chấm bộ này, bộ chấm đã được sửa một lỗi: công thức cộng một ô ở nhiều sheet từng bị tính là một quan hệ (tìm thấy một sheet là đủ), nay mỗi sheet là một quan hệ. Lỗi lộ ra vì phương án tìm đủ các sheet lại bị chấm là thừa.

## 5b. Phương án kết hợp

- Lệnh chạy chung Ngày 3, 4, 5: `.venv/bin/python -m ingest.relations file.xlsx --all`. Phần code ghép nằm trong `ingest/relations.py`; code không sửa số của công cụ nào và không đọc chữ nhãn trong file.
- Các bước (vai trò từng công cụ ở mục 2):
  1. ks-xlsx-parser chia bảng một lần. Ngày 4 và Ngày 5 dùng chung kết quả này.
  2. Ngày 4 cho ba giá trị của mỗi ô công thức (số đang lưu, công thức, số tính lại) và các dấu hiệu cần người kiểm.
  3. openpyxl tách mỗi công thức ra các ô nó dùng. Các cách viết đặc biệt được đổi về ô thật: tên → ô (tên riêng của sheet dùng trước), dãy sheet → từng sheet, cả cột → phần có dữ liệu, số thứ tự file liên kết → tên file.
  4. Với INDIRECT: code chép phần hàm đó vào vài ô phụ trong một bản sao của file, hỏi nó trỏ tới dòng nào, cột nào, sheet nào. LibreOffice tính bản sao và trả lời. File gốc không bị sửa. Nếu LibreOffice không tính được thì ô chỉ được đánh dấu, không đoán.
  5. Từ quan hệ ô → ô, gom lên bảng → bảng (theo bảng chứa ô) và sheet → sheet. Từ các ô chỉ cộng, dựng cây Tổng → Tiểu kế → Dòng.
- Kiểm không làm mất gì của các ngày trước: trên 9 file, kết quả khi chạy chung trùng từng ô với khi chạy riêng Ngày 4 và Ngày 5. Ngày 4 nay cũng dùng bước 3 để ghi danh sách ô nguồn của mỗi công thức; trên 37 file dùng để đo Ngày 4, các dấu hiệu cần người kiểm không đổi ở ô nào, và danh sách ô nguồn đúng hơn ở 14 ô.
- Kết quả của lệnh `--all` gồm ba phần: `blocks` (bảng, Ngày 3), `layers` (ba giá trị và dấu hiệu, Ngày 4), `relations` (quan hệ, Ngày 5). Ví dụ ô chọn tháng của file S5 trong phần `relations`:

  ```json
  {"formula": "=INDIRECT(\"'\"&B9&\"'!B7\")",
   "reads": ["四半期集計!B9", "5月!B7"], "resolved": ["5月!B7"],
   "indirect": true, "external": []}
  ```

  `reads` là các ô công thức dùng; `resolved` là ô thật do LibreOffice tính ra; `indirect: true` là dấu để người kiểm xem lại.
- Kiểm tra sau khi nâng phiên bản công cụ: chạy `.venv/bin/python -m bench.eval_d5_relations --check` và `.venv/bin/python -m bench.eval_d4_flags --check`. Lệnh báo lỗi nếu số đúng, thiếu hoặc thừa khác lần đo này.
- Xem kết quả trên trang `/days`, mục D5:
  - bảng Đúng / Thiếu / Thừa của phương án;
  - tab "Trường hợp tiêu biểu": 12 ví dụ vẽ sẵn, mỗi ví dụ có nút "Mở trong file";
  - tab "Xem từng file": 4 cách xem Ô → Ô, Bảng → Bảng, Sheet → Sheet, Cây Tổng → Tiểu kế → Dòng. Mỗi ô công thức ghi giá trị, câu "ô này để làm gì", công thức, và các ô nó lấy số kèm giá trị. Sheet được đánh số ①②③ và ghi kèm tên tiếng Việt.

## 5c. Tài nguyên và cấu hình chạy

Phần cứng: Không cần GPU, LLM hay OCR. Mọi công cụ chạy bằng CPU.

| Phương án | Thời gian mỗi file (trung bình 9 file) |
|---|---|
| Cách của Ngày 4 (chỉ phần dò ô) | 0,007 giây |
| Bỏ bước LibreOffice | 0,28 giây |
| Phương án đề xuất (phần tìm quan hệ) | 0,40 giây |
| Phương án đề xuất, chạy chung Ngày 3, 4, 5 (`--all`) | 1,2 giây (nhanh nhất 1,0, chậm nhất 1,9) |

Thời gian đo bên trong chương trình, không tính lúc khởi động Python. Phương án chỉ chạy thêm LibreOffice để tính INDIRECT khi file có hàm này (trong bộ: file S5, khoảng 1,1 giây).

Máy kiểm tra: Intel Core i5-14400F (16 luồng), 30 GB RAM, Linux 7.0, Python 3.14.4.

Phiên bản công cụ: openpyxl 3.1.5 (MIT), python-calamine 0.9.1 (MIT), LibreOffice 26.2 (MPL-2.0), ks-xlsx-parser 0.2.1 (MIT).

Cách gọi từng công cụ:

- openpyxl: đọc file với `data_only=False` để lấy công thức. Tên đặt cho ô lấy từ `wb.defined_names` (cả file) và `ws.defined_names` (từng sheet). Công thức được tách bằng `openpyxl.formula.tokenizer.Tokenizer`.
- python-calamine: `to_python(skip_empty_area=False)`, giống Ngày 4.
- LibreOffice: chạy không giao diện (`--headless --convert-to xlsx`), luôn tính lại khi mở. Với INDIRECT, các ô phụ được đặt dưới phần có dữ liệu của cùng sheet, trong bản sao của file.
- ks-xlsx-parser: `parse_workbook(path)` chạy riêng, giống Ngày 3 và Ngày 4.

Không có bước xử lý trước hay sau nào ngoài phần code ghép kết quả.
