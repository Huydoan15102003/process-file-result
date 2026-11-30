# Báo cáo D6: Trích xuất PDF có lớp chữ

> Chỗ có dòng **[KÉO ẢNH: tên_file]** là nơi dán ảnh cùng tên trong thư mục `reports/d6_images/`.

Ngày 6 đo việc đọc PDF có lớp chữ (PDF xuất từ Excel, Word…) ra chữ, số, bảng và vị trí trên trang, rồi đối chiếu từng ô với file Excel gốc.

**Kết quả:** trong bảng dùng Camelot, ngoài bảng dùng pdfplumber. Trên 37 PDF, phương án đọc đủ 1499/1499 số, 2258/2260 chữ, đúng 1717/1768 ô bảng. Đầu ra là bảng có tên cột như khi đọc Excel, 96% giá trị nằm đúng cột.

**Còn yếu:** hai bảng nối nhau bằng đường kẻ chung bị gộp làm một; bảng không kẻ khung đôi khi dính chữ hai cột.

## 1. Phạm vi và phương pháp đánh giá

- Mục tiêu: so đầu ra của từng công cụ với đáp án lưu cùng lúc với file:
  1. Chữ và số có đủ, đúng từng ký tự không?
  2. Mỗi ô có vị trí trên trang không, có khớp hàng, cột trong Excel không?
  3. Bảng có tách đúng không (không gộp, không cắt đôi, ô đúng hàng, đúng cột)?
  4. Mỗi ô có đối chiếu được về ô trong file Excel gốc không?
  5. Đầu ra có dùng ngay được cho bước sau (hỏi đáp, tìm kiếm, phép kiểm) không: giá trị nằm dưới cột tên gì, dòng nào là dòng tổng, số đã đổi sang giá trị để tính chưa?
- Phạm vi: 37 PDF, 103 trang, 4723 ô, 109 bảng. Gồm báo giá, hoá đơn (15 file), file trộn bảng và văn bản (11), bảng dữ liệu (8), văn bản (3); 15 file có nhiều sheet. 19 PDF khác có sheet rộng hơn khổ giấy được chấm riêng (mục 4.3).
- Công cụ thử nghiệm:
  - pdfplumber: chữ, vị trí từng từ, đường kẻ, bảng có kẻ khung.
  - Camelot: tách bảng, cả bảng có kẻ khung lẫn không kẻ khung.
  - pypdfium2: chữ và vị trí từng đoạn (thay PyMuPDF, vì giấy phép AGPL của PyMuPDF không dùng được).
  - Docling: phân tích bố cục và bảng bằng model, chạy CPU.
  - Đo rồi loại: pdftotext, pypdf, Camelot chỉ dựng bảng từ đường kẻ, Camelot chỉ dựng bảng theo chữ.

## 2. Kết luận

**Phương án đề xuất:** Trong bảng dùng Camelot, ngoài bảng dùng pdfplumber.

- Trong bảng: lấy toàn bộ dữ liệu của Camelot (chữ từng ô, vị trí ô, ô gộp).
- Ngoài bảng: lấy chữ của pdfplumber (tiêu đề, khách hàng, số báo giá, ghi chú) kèm vị trí từng dòng.
- Có file Excel gốc thì mỗi ô bảng được ghi địa chỉ ô Excel; ô không khớp ô Excel nào được đánh dấu "không chắc".

**Camelot hay pdfplumber đọc bảng tốt hơn?** (ô bảng đọc đúng, 104 bảng)

| Loại bảng | Camelot | pdfplumber |
|---|---|---|
| Có kẻ khung (97 bảng) | 1525/1546 | 1525/1546 |
| Không kẻ khung (7 bảng) | **192/222** | 20/222 |
| Tổng | **1717/1768** | 1545/1768 |

Bảng có kẻ khung: hai công cụ ngang nhau, so từng ô trên 3948 ô chỉ khác 1 ô (Camelot đúng). Bảng không kẻ khung: pdfplumber gần như không thấy bảng. Vì vậy dữ liệu trong bảng lấy hết từ Camelot.

**Đầu ra** cùng dạng với đầu ra khi đọc Excel, nên các bước sau dùng chung cho cả hai loại file:

- mỗi bảng có tên cột (tiêu đề nhiều tầng được ghép, ví dụ `金額（円） / 単価`) và dòng có loại (dữ liệu, tổng, mục);
- mỗi giá trị có chữ in trên trang, giá trị để tính, mức chắc chắn, nguồn (trang, vị trí, ô Excel).

Ví dụ dòng ヤマボウシ của file C3: 品名 = ヤマボウシ, 数量 = 2, 単価 = 22000 (in `22,000`, trang 1, ô Excel I11), 金額 = 44000.

**Tại sao phải kết hợp hai công cụ?**

- Camelot chỉ trả bảng, bỏ chữ ngoài bảng: một mình Camelot chỉ có 1927/2260 ô chữ.
- pdfplumber không thấy bảng không kẻ khung: file B1 khớp 6/164 ô, Camelot 164/164.
- Chữ thuần (không tách bảng) trộn hai bảng đặt cạnh nhau trên cùng một dòng (file C4: `フィルター清掃 4 2,200 8,800 監視センサー取付 4 12,000 48,000`).

**Khả năng:**

| Yêu cầu | Đánh giá |
|---|---|
| Chữ và số | Đáp ứng |
| Vị trí trên trang | Đáp ứng |
| Tách bảng | Đáp ứng một phần: hai bảng nối bằng đường kẻ chung bị gộp (mục 4.1) |
| Bảng có tên cột, loại dòng, số để tính | Đáp ứng: 96% giá trị đúng cột |
| Đối chiếu với ô Excel | Đáp ứng khi có file Excel gốc |

**Độ chính xác trên 37 PDF:**

| Chỉ số | Kết quả |
|---|---|
| Chữ | 2258/2260 |
| Số (từ 3 chữ số) | 1499/1499 |
| Ô bảng đọc đúng | 1717/1768 |
| Giá trị nằm đúng cột | 2942/3062 |
| Loại dòng đúng (dữ liệu, tổng…) | 3264/3270 |
| Ô có vị trí trên trang | 2025/2233 |
| Ô bảng gán đúng địa chỉ Excel | 3816/4283 được gán, đúng cả 3816 |

**Tốc độ:** 2,4 giây mỗi file, chỉ dùng CPU.

**Hạn chế:**

- Hai bảng nối bằng đường kẻ chung bị gộp làm một (mục 4.1).
- Bảng không kẻ khung: chữ hai cột sát nhau có thể dính làm một ô (mục 4.2).
- Chữ dài tràn qua vạch kẻ bị chia làm hai ô (mục 4.4).
- Khung tổng in tách khỏi bảng chính mất tên cột, chỉ còn cặp nhãn – giá trị (`工事費計（A+B） | 291,200`).
- PDF không ghi tên sheet (mục 4.3).

## 3. Xếp hạng công cụ

| Hạng | Công cụ | Ưu điểm | Hạn chế |
|---|---|---|---|
| 1 | Kết hợp Camelot + pdfplumber (đề xuất) | Đủ chữ, số; bảng tốt nhất; bảng có tên cột; đối chiếu được ô Excel | Hai bảng nối bằng đường kẻ chung bị gộp |
| 2 | Camelot | Đọc được cả bảng không kẻ khung | Bỏ chữ ngoài bảng |
| 3 | pdfplumber | Đủ chữ, vị trí chính xác nhất | Không thấy bảng không kẻ khung |
| 4 | pypdfium2 | Nhanh nhất | Không tách bảng |
| 4 | Docling | Có bố cục và bảng trong một công cụ | Chậm nhất (8,2 giây mỗi file), bảng kém hơn Camelot |

Loại: pdftotext (giấy phép GPL, không tách bảng), pypdf (không có vị trí, không có bảng), Camelot chỉ dựng từ đường kẻ (không thấy bảng không kẻ khung), Camelot chỉ dựng theo chữ (gộp nhiều bảng).

**Số đo** (37 PDF):

| Công cụ | Chữ | Số | Ô bảng đúng | Ô có vị trí | Giây / file |
|---|---|---|---|---|---|
| Kết hợp (đề xuất) | 2258/2260 | 1499/1499 | **1717/1768** | 2025/2233 | 1,49 |
| Camelot | 1927/2260 | 1466/1499 | **1717/1768** | 1891/2233 | 1,43 |
| pdfplumber | 2260/2260 | 1499/1499 | 1545/1768 | 2029/2233 | 0,09 |
| Docling | 2230/2260 | 1499/1499 | 1552/1768 | 1943/2233 | 8,17 |
| pypdfium2 | 2260/2260 | 1499/1499 | – | 1936/2233 | 0,03 |

## 4. Lỗi ghi nhận

### 4.1 Hai bảng nối bằng ô gộp trải ngang bị gộp làm một

File C5 (báo giá chuyển văn phòng): bảng 什器・備品 bên trái và bảng 作業・運搬 bên phải có các dòng nhóm `A：本社 5F 執務室`… là ô gộp trải ngang qua cả hai bảng.

- Nguyên nhân: ô gộp có viền, in ra thành một đường kẻ liền nối hai bảng. Camelot, pdfplumber và Docling đều thấy một lưới chung.
- Hướng xử lý: tách lại cần luật riêng về bố cục; trường hợp này để người rà soát, như ở Ngày 3.

File PDF gốc (trang 1):
**[KÉO ẢNH: d6_c5_bang_noi_pdf.png]**
Đầu ra: hai bảng thành một, hàng tiêu đề lặp tên cột của cả hai bảng; các nhóm sau không có tên cột:
**[KÉO ẢNH: d6_c5_dau_ra.png]**

### 4.2 Bảng không kẻ khung: chữ hai cột sát nhau bị dính

File C2 (hoá đơn suất ăn), trang 2: cột ngày và cột nội dung đứng sát nhau, Camelot đọc `2025/10/03 幕の内弁当` thành một ô; phần sau của bảng bị tách riêng và không có tên cột.

- Nguyên nhân: không có đường kẻ, Camelot đoán cột theo khoảng trống giữa các chữ; ở đây không có khoảng trống.
- Hướng xử lý: có file Excel gốc thì đối soát Excel phát hiện cả 6 ô. Trên 37 PDF, bảng không kẻ khung có 10 ô đọc sai, đối soát Excel phát hiện cả 10.

File PDF gốc (trang 2):
**[KÉO ẢNH: d6_c2_khong_ke_khung_pdf.png]**
Đầu ra: ô vàng là giá trị không chắc (ngày và tên món dính làm một):
**[KÉO ẢNH: d6_c2_dau_ra.png]**

### 4.3 File nhiều sheet và sheet rộng hơn khổ giấy

- Mỗi sheet in từ trang mới, nhưng PDF không ghi tên sheet. Có file Excel gốc thì phương án tìm được sheet của 95/98 trang (3 trang quá ít chữ để xác định).
- Sheet rộng hơn khổ giấy bị cắt theo cột: cột bên phải in sang trang sau, mất cột khoá (ví dụ file B4: trang 2 có `状態`, `在庫金額` nhưng không có mã SKU). 19/56 PDF thuộc loại này, chấm riêng:

| Công cụ | Chữ | Số | Ô bảng đúng |
|---|---|---|---|
| Kết hợp (đề xuất) | 993/1001 | 1840/1840 | 695/811 |
| pdfplumber | 996/1001 | 1840/1840 | 503/811 |
| Docling | 989/1001 | 1839/1840 | 559/811 |

Chữ và số vẫn gần đủ; ô bảng đúng thấp hơn (695/811), thứ tự công cụ không đổi.

### 4.4 Chữ dài tràn qua vạch kẻ bị chia làm hai

File C3 (bảng kê thuê phòng họp): chữ `キャンセル返金（10/31分）` dài hơn ô nên in tràn sang ô bên cạnh, và bị đọc thành hai ô `キャンセル返金（` và `10/31分）`.

- Nguyên nhân: Excel cho chữ tràn sang ô trống bên cạnh, trên PDF chữ nằm vắt qua vạch kẻ; Camelot chia chữ theo vạch kẻ ô.
- Hướng xử lý: đối soát Excel phát hiện cả hai mảnh. Trên 37 PDF có 5 ô loại này.

File PDF gốc (trang 1):
**[KÉO ẢNH: d6_c3kaigi_tran_chu_pdf.png]**
Đầu ra: hai mảnh chữ tô vàng (không chắc); số âm `(5,000)` được đổi thành -5000:
**[KÉO ẢNH: d6_c3kaigi_dau_ra.png]**

### Các trường hợp đọc đúng

File C3 (báo giá công trình cảnh quan): hai bảng kẻ khung, số thứ tự sát tên hàng; đọc đúng 31/31 ô, tiêu đề hai tầng ghép thành `金額（円） / 単価`.

File PDF gốc (trang 1):
**[KÉO ẢNH: d6_c3_camelot_bang_pdf.png]**
Đầu ra:
**[KÉO ẢNH: d6_c3_dau_ra.png]**

File C4 (báo giá bảo trì điều hoà trên 方眼紙): hai bảng đặt cạnh nhau được tách đúng, 25/25 ô, 38/38 chữ.

File PDF gốc (trang 1):
**[KÉO ẢNH: d6_c4_hai_bang_canh_nhau_pdf.png]**
Đầu ra:
**[KÉO ẢNH: d6_c4_dau_ra.png]**

File B1 (danh sách sản phẩm, không kẻ khung): 164/164 ô, đủ 6 cột.

File PDF gốc (trang 1):
**[KÉO ẢNH: d6_b1_khong_ke_khung_pdf.png]**
Đầu ra (các dòng đầu):
**[KÉO ẢNH: d6_b1_dau_ra.png]**

File D2 (bảng chấm công): tiêu đề nhiều cột hẹp tách đúng; giờ đọc thành giờ (06:00); dòng 合計 nhận là dòng tổng.

File PDF gốc (trang 2):
**[KÉO ẢNH: d6_d2_tieu_de_dinh_pdf.png]**
Đầu ra:
**[KÉO ẢNH: d6_d2_dau_ra.png]**

File C7 (báo giá gian hàng triển lãm), bảng tổng hợp: 小計, 合計（税抜）, 総額（税込） nhận là dòng tổng; số âm `-50,000` đổi đúng.

File PDF gốc (trang 1):
**[KÉO ẢNH: d6_c7_doi_soat_excel_pdf.png]**
Đầu ra (bảng tổng hợp):
**[KÉO ẢNH: d6_c7_dau_ra.png]**

## 5b. Phương án kết hợp

1. Trang có lớp chữ thì đọc lớp chữ; trang không có chuyển sang bước đọc ảnh.
2. Camelot tách bảng: ô, vị trí ô, ô gộp.
3. pdfplumber đọc chữ ngoài bảng kèm vị trí.
4. Phép kiểm tính tiền: số lượng × đơn giá = thành tiền, cộng các dòng = dòng tổng.
5. Có file Excel gốc: gán sheet cho từng trang và ô Excel cho từng ô bảng; không chắc thì để trống, không đoán.
6. Dựng bảng có cấu trúc bằng đúng bước đang dùng cho Excel: nhận dòng tiêu đề, ghép tiêu đề nhiều tầng, xếp loại dòng, đổi số (kể cả số âm ▲, △, (…)), phần trăm, ngày giờ sang giá trị.

Phương án không tự sửa số; giá trị nghi ngờ được đánh dấu "không chắc".

**Kết quả các phần kiểm tra (37 PDF):**

| Phần kiểm tra | Kết quả |
|---|---|
| Đối soát Excel | Đúng sheet 95/98 trang; gán đúng 3816/3816 ô; phát hiện 20/20 ô Camelot đọc sai và 18 ô PDF khác file Excel |
| Phép kiểm tính tiền | 124 dòng số lượng × đơn giá, 73 dòng tổng; 14 chỗ không khớp |
| Bảng có cấu trúc | Đúng cột 2942/3062; loại dòng 3264/3270; số 1791/1791 |

14 chỗ phép kiểm tính tiền không khớp:

- 2 lỗi thật của tài liệu: file D1, dòng 合計 gõ tay lệch 50,000 so với cộng các dòng.
- 2 lỗi đọc: bảng pivot, ba ô bị dính thành `300 340 455`.
- 10 chỗ phép kiểm hiểu sai bảng: cột %, dòng tổng con, dòng có ba thừa số (人数 × 日数 × 単価)…

18 ô PDF khác file Excel (phương án đọc đúng PDF):

- 12 ô: file để chế độ tính tay, PDF in số mới, file còn lưu số cũ.
- 4 ô: ngày tự cập nhật (TODAY, NOW).
- 2 ô: chữ bị cắt khi in.

120 giá trị sai cột:

- 48: khung tổng in tách khỏi bảng chính.
- 37: chính file Excel lấy dòng mục `◎什器・備品　内訳` làm tên cột, PDF lấy `品名`.
- 20: bảng toàn chữ, khó phân biệt tiêu đề với nội dung.
- 15: phần sau của bảng hoá đơn bị tách (mục 4.2).

Xem từng trang trên /days, mục D6: ảnh PDF gốc đặt cạnh bảng đầu ra; rê chuột lên một giá trị thì chỗ của nó trên PDF sáng lên.

## 5c. Tài nguyên và cấu hình chạy

Không cần GPU, LLM hay OCR; mọi công cụ chạy bằng CPU (Intel Core i5-14400F, 30 GB RAM).

| Công cụ | Thời gian mỗi file |
|---|---|
| pypdfium2 | 0,03 giây |
| pdfplumber | 0,09 giây |
| Camelot | 1,43 giây |
| Docling | 8,17 giây |
| Toàn bộ phương án (đọc, đối soát Excel, dựng bảng có cấu trúc) | 2,40 giây |

Phiên bản: pypdfium2 5.14.0, pdfplumber 0.11.10, Camelot 2.0.0, Docling 2.150.1, LibreOffice 26.2 (đối soát Excel).
