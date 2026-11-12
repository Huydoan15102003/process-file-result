# Kết quả soi trực tiếp 32 file PDF

Ngày: 2026-11-09. **Số dev:** đo trên các file đã dùng để thử và chỉnh (10 báo giá Estimate, 23 file trong `02_PDF` và `pdf_hard`), chưa phải kết quả trên dữ liệu mới.

## Cách soi

- Không dùng điểm tự động. Với mỗi file: mở ảnh trang gốc (render bằng pdftoppm), đặt cạnh kết quả của từng công nghệ (đúng dữ liệu hiển thị ở các tab trên giao diện `/pdf`, lấy từ `out/ui/readers/<file>.json`), ghi lỗi kèm vị trí.
- Vị trí ghi theo giao diện: **mục** = thứ tự khối trên trang (đếm từ 1), **dòng** = thứ tự dòng trong bảng (đếm từ 1).
- Mỗi công nghệ một lần chạy (lần đang hiển thị trên giao diện). Lỗi chữ (đọc sai một chữ Hán, phồn thể/giản thể) được ghi nhưng không tính vào mức.
- Estimate_02 (biểu mẫu) theo đánh giá của người kiểm: không ra được cặp nhãn → giá trị là hỏng nặng, kể cả khi giá trị còn dạng dòng chữ.
- 1 file có mật khẩu (h10) không đọc. Camelot và pdfplumber không chạy được trên 7 file scan; Gemma chỉ chạy 10 báo giá.

**4 mức.** Luật Tốt / Sửa nhẹ / Hỏng đặt trước khi soi; sau khi soi, mức Hỏng được tách làm hai để thấy rõ chỗ nào mất tiền:

| Mức | Nghĩa |
| --- | --- |
| Tốt | Đủ bảng, tách đúng; mọi số tiền có mặt, đúng hàng, đúng cột |
| Sửa nhẹ | Đủ tiền nhưng sai cấu trúc: gộp bảng, cả trang một bảng, lệch cột, dồn hàng, nhãn tách khỏi số. Bước sau có thể sửa |
| Hỏng nhẹ | Tiền đúng hết, nhưng có chữ hoặc dòng trống bị bịa hay thiếu (dòng ¥0 thừa, chữ bị cắt được tự viết tiếp, câu tự mô tả), hoặc mất ô 見積金額 khi số đó vẫn còn ở dòng tổng |
| Hỏng nặng | Mất bảng; mất hoặc sai số tiền / số lượng; bịa số; tin lớp chữ ẩn bị sai; mất giá trị của biểu mẫu |

## Tổng hợp

**Cả 32 file** (số file theo mức):

| Công nghệ | Tốt | Sửa nhẹ | Hỏng nhẹ | Hỏng nặng | Không chạy |
| --- | --- | --- | --- | --- | --- |
| Camelot | 3 | 18 | 0 | 4 | 7 |
| pdfplumber | 1 | 13 | 0 | 11 | 7 |
| MinerU | 7 | 17 | 6 | 2 | 0 |
| PaddleOCR-VL | 5 | 15 | 1 | 11 | 0 |
| PP-Structure | 3 | 3 | 1 | 25 | 0 |
| YomiToku | 11 | 13 | 1 | 7 | 0 |
| HunyuanOCR | 1 | 11 | 3 | 17 | 0 |
| Qwen 27B | 14 | 12 | 5 | 1 | 0 |
| Gemma 31B | 5 | 5 | 0 | 0 | 22 |

**10 báo giá thật** (số file theo mức):

| Công nghệ | Tốt | Sửa nhẹ | Hỏng nhẹ | Hỏng nặng | Không chạy |
| --- | --- | --- | --- | --- | --- |
| Camelot | 2 | 7 | 0 | 1 | 0 |
| pdfplumber | 0 | 7 | 0 | 3 | 0 |
| MinerU | 3 | 5 | 1 | 1 | 0 |
| PaddleOCR-VL | 3 | 5 | 0 | 2 | 0 |
| PP-Structure | 1 | 1 | 0 | 8 | 0 |
| YomiToku | 3 | 5 | 1 | 1 | 0 |
| HunyuanOCR | 0 | 3 | 0 | 7 | 0 |
| Qwen 27B | 5 | 5 | 0 | 0 | 0 |
| Gemma 31B | 5 | 5 | 0 | 0 | 0 |

**9 file mẫu có lớp chữ** (số file theo mức):

| Công nghệ | Tốt | Sửa nhẹ | Hỏng nhẹ | Hỏng nặng | Không chạy |
| --- | --- | --- | --- | --- | --- |
| Camelot | 1 | 8 | 0 | 0 | 0 |
| pdfplumber | 1 | 5 | 0 | 3 | 0 |
| MinerU | 2 | 6 | 1 | 0 | 0 |
| PaddleOCR-VL | 2 | 4 | 0 | 3 | 0 |
| PP-Structure | 1 | 1 | 0 | 7 | 0 |
| YomiToku | 5 | 2 | 0 | 2 | 0 |
| HunyuanOCR | 1 | 3 | 1 | 4 | 0 |
| Qwen 27B | 4 | 4 | 1 | 0 | 0 |
| Gemma 31B | 0 | 0 | 0 | 0 | 9 |

**13 file làm khó** (số file theo mức):

| Công nghệ | Tốt | Sửa nhẹ | Hỏng nhẹ | Hỏng nặng | Không chạy |
| --- | --- | --- | --- | --- | --- |
| Camelot | 0 | 3 | 0 | 3 | 7 |
| pdfplumber | 0 | 1 | 0 | 5 | 7 |
| MinerU | 2 | 6 | 4 | 1 | 0 |
| PaddleOCR-VL | 0 | 6 | 1 | 6 | 0 |
| PP-Structure | 1 | 1 | 1 | 10 | 0 |
| YomiToku | 3 | 6 | 0 | 4 | 0 |
| HunyuanOCR | 0 | 5 | 2 | 6 | 0 |
| Qwen 27B | 5 | 3 | 4 | 1 | 0 |
| Gemma 31B | 0 | 0 | 0 | 0 | 13 |

**Điều thấy được:**

- **Mất hoặc sai tiền (hỏng nặng), cả 32 file:** Qwen 1, MinerU 2, Camelot 4 (trên 25 file đọc được), YomiToku 7, pdfplumber 11, PaddleOCR-VL 11, HunyuanOCR 17, PP-Structure 25. Gemma 0 trên 10 báo giá.
- **10 báo giá thật:** Camelot, MinerU, YomiToku, Qwen, Gemma không làm mất hay sai số tiền nào. Biểu mẫu E02 (không có tiền): chỉ Qwen và Gemma ra đúng cặp nhãn → giá trị; mọi bên vừa GPU đều hỏng nặng.
- **Gộp bảng** là lỗi hay gặp nhất: trên 6 báo giá có hai bảng đặt cạnh nhau (E04, E06–E10), Camelot, MinerU, PaddleOCR-VL gộp cả 6; YomiToku 3, Qwen 3, Gemma 1; pdfplumber coi cả trang là một bảng ở mọi báo giá. Tiền không mất.
- **Lớp chữ có thể sai** (h07): Camelot, pdfplumber ra ¥1,987,645 / ¥258,600 / ¥1,806,950 theo lớp chữ ẩn, trong khi ảnh trang in ¥1,769,845 / ¥285,600 / ¥1,608,950. Mọi bộ đọc ảnh ra đúng. Vì vậy lớp chữ là nguồn thứ hai để so, không phải đáp án tuyệt đối.
- **Scan (7 file):** hỏng nặng Qwen 0, MinerU 1 (h12 FAX viết tay, mất tổng 928,000), PaddleOCR-VL 3, YomiToku 3, HunyuanOCR 4, PP-Structure 6.
- **Số viết kanji (h09):** không bộ nào đổi ra chữ số; Camelot, pdfplumber đọc chữ dọc thành chuỗi xáo trộn.

## Bảng mức từng file

**10 báo giá thật**

| File | Camelot | pdfplumber | MinerU | PaddleOCR-VL | PP-Structure | YomiToku | HunyuanOCR | Qwen 27B | Gemma 31B |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | Tốt | Sửa nhẹ | Tốt | Tốt | **Hỏng nặng** | Hỏng nhẹ | Sửa nhẹ | Sửa nhẹ | Tốt |
| E02 | **Hỏng nặng** | **Hỏng nặng** | **Hỏng nặng** | **Hỏng nặng** | **Hỏng nặng** | **Hỏng nặng** | **Hỏng nặng** | Tốt | Tốt |
| E03 | Tốt | Sửa nhẹ | Tốt | Tốt | Sửa nhẹ | Tốt | **Hỏng nặng** | Sửa nhẹ | Tốt |
| E04 | Sửa nhẹ | Sửa nhẹ | Sửa nhẹ | Sửa nhẹ | **Hỏng nặng** | Sửa nhẹ | **Hỏng nặng** | Tốt | Tốt |
| E05 | Sửa nhẹ | Sửa nhẹ | Tốt | Tốt | Tốt | Tốt | Sửa nhẹ | Tốt | Sửa nhẹ |
| E06 | Sửa nhẹ | Sửa nhẹ | Sửa nhẹ | Sửa nhẹ | **Hỏng nặng** | Tốt | Sửa nhẹ | Tốt | Sửa nhẹ |
| E07 | Sửa nhẹ | **Hỏng nặng** | Sửa nhẹ | Sửa nhẹ | **Hỏng nặng** | Sửa nhẹ | **Hỏng nặng** | Sửa nhẹ | Sửa nhẹ |
| E08 | Sửa nhẹ | Sửa nhẹ | Sửa nhẹ | Sửa nhẹ | **Hỏng nặng** | Sửa nhẹ | **Hỏng nặng** | Sửa nhẹ | Sửa nhẹ |
| E09 | Sửa nhẹ | **Hỏng nặng** | Hỏng nhẹ | Sửa nhẹ | **Hỏng nặng** | Sửa nhẹ | **Hỏng nặng** | Tốt | Tốt |
| E10 | Sửa nhẹ | Sửa nhẹ | Sửa nhẹ | **Hỏng nặng** | **Hỏng nặng** | Sửa nhẹ | **Hỏng nặng** | Sửa nhẹ | Sửa nhẹ |

**9 file mẫu có lớp chữ**

| File | Camelot | pdfplumber | MinerU | PaddleOCR-VL | PP-Structure | YomiToku | HunyuanOCR | Qwen 27B |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Basic | Sửa nhẹ | **Hỏng nặng** | Sửa nhẹ | **Hỏng nặng** | **Hỏng nặng** | Sửa nhẹ | Sửa nhẹ | Sửa nhẹ |
| construction_discount | Sửa nhẹ | Sửa nhẹ | Sửa nhẹ | **Hỏng nặng** | **Hỏng nặng** | Tốt | Sửa nhẹ | Tốt |
| construction_cost | Sửa nhẹ | Sửa nhẹ | Sửa nhẹ | Sửa nhẹ | **Hỏng nặng** | Tốt | **Hỏng nặng** | Tốt |
| estimate-of-construction | Sửa nhẹ | Sửa nhẹ | Hỏng nhẹ | Sửa nhẹ | **Hỏng nặng** | Tốt | Hỏng nhẹ | Hỏng nhẹ |
| statutory_welfare | Tốt | Tốt | Tốt | Tốt | Sửa nhẹ | Tốt | Sửa nhẹ | Tốt |
| estimate_template1_1 | Sửa nhẹ | **Hỏng nặng** | Sửa nhẹ | **Hỏng nặng** | **Hỏng nặng** | **Hỏng nặng** | **Hỏng nặng** | Sửa nhẹ |
| r4_02_borderless | Sửa nhẹ | **Hỏng nặng** | Sửa nhẹ | Sửa nhẹ | **Hỏng nặng** | Sửa nhẹ | **Hỏng nặng** | Tốt |
| r4_03_price_ruled | Sửa nhẹ | Sửa nhẹ | Sửa nhẹ | Sửa nhẹ | **Hỏng nặng** | **Hỏng nặng** | **Hỏng nặng** | Sửa nhẹ |
| r4_04_two_column | Sửa nhẹ | Sửa nhẹ | Tốt | Tốt | Tốt | Tốt | Tốt | Sửa nhẹ |

**13 file làm khó**

| File | Camelot | pdfplumber | MinerU | PaddleOCR-VL | PP-Structure | YomiToku | HunyuanOCR | Qwen 27B |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| h01 scan nghiêng | – | – | Hỏng nhẹ | Sửa nhẹ | **Hỏng nặng** | Sửa nhẹ | Hỏng nhẹ | Hỏng nhẹ |
| h02 FAX | – | – | Sửa nhẹ | **Hỏng nặng** | **Hỏng nặng** | Sửa nhẹ | **Hỏng nặng** | Tốt |
| h03 ảnh chụp | – | – | Hỏng nhẹ | Sửa nhẹ | Hỏng nhẹ | **Hỏng nặng** | Sửa nhẹ | Tốt |
| h04 100 dpi | – | – | Sửa nhẹ | **Hỏng nặng** | **Hỏng nặng** | Tốt | Sửa nhẹ | Tốt |
| h12 FAX viết tay | – | – | **Hỏng nặng** | **Hỏng nặng** | **Hỏng nặng** | **Hỏng nặng** | **Hỏng nặng** | Hỏng nhẹ |
| r5_03 scan | – | – | Sửa nhẹ | Sửa nhẹ | **Hỏng nặng** | Sửa nhẹ | **Hỏng nặng** | Tốt |
| r5_02 đơn scan | – | – | Sửa nhẹ | Sửa nhẹ | **Hỏng nặng** | **Hỏng nặng** | **Hỏng nặng** | Sửa nhẹ |
| h05 xoay 90° | Sửa nhẹ | **Hỏng nặng** | Tốt | **Hỏng nặng** | **Hỏng nặng** | **Hỏng nặng** | **Hỏng nặng** | Tốt |
| h06 lẫn scan | **Hỏng nặng** | **Hỏng nặng** | Sửa nhẹ | **Hỏng nặng** | **Hỏng nặng** | Sửa nhẹ | Sửa nhẹ | Sửa nhẹ |
| h07 lớp chữ sai | **Hỏng nặng** | **Hỏng nặng** | Hỏng nhẹ | Sửa nhẹ | **Hỏng nặng** | Tốt | Hỏng nhẹ | Hỏng nhẹ |
| h08 dấu, chữ chìm | Sửa nhẹ | Sửa nhẹ | Hỏng nhẹ | Hỏng nhẹ | **Hỏng nặng** | Sửa nhẹ | **Hỏng nặng** | Hỏng nhẹ |
| h09 số kanji | **Hỏng nặng** | **Hỏng nặng** | Sửa nhẹ | Sửa nhẹ | Sửa nhẹ | Sửa nhẹ | Sửa nhẹ | Sửa nhẹ |
| h11 font không nhúng | Sửa nhẹ | **Hỏng nặng** | Tốt | **Hỏng nặng** | Tốt | Tốt | Sửa nhẹ | **Hỏng nặng** |

## Ghi chép từng file

Mỗi dòng: tab trên giao diện, mức, lỗi thấy được kèm vị trí. Tên viết tắt: Paddle = PaddleOCR-VL, PP-St = PP-Structure, Yomi = YomiToku, Hunyuan = HunyuanOCR.

### 10 báo giá thật (1)


**E01**: 2 bảng tổng nhỏ + 2 bảng chi tiết cạnh nhau (月額 trái, 初期 phải, 内訳 ¥116,000).

- Camelot: Tốt — 4 bảng tách riêng; mục 12–15 chữ lặp lại số (nguy cơ đếm 2 lần).
- pdfplumber: Sửa nhẹ — cả trang 1 bảng 13 cột; dòng 25 ¥1,600 và ¥116,000 chung dòng.
- MinerU: Tốt. Paddle: Tốt (chữ sai ブラン, 稅). Gemma: Tốt.
- PP-St: Hỏng nặng — mục 13 dòng 19 "初期費用 内訳" mất ¥116,000.
- Yomi: Hỏng nhẹ — mục 7 chữ thừa "さん", "145" cạnh 作成日; bảng và số đúng.
- Hunyuan: Sửa nhẹ (sát hỏng) — mục 18 dòng 4 "¥5,9801¥5,980" dồn 3 ô; mục 20 dòng 19, 21 lệch cột; dòng 26 ¥116,000 ở cột 1.
- Qwen: Sửa nhẹ — mục 8, 9 nhãn lên header; mục 10 nhãn tiểu kế lệch cột.


**E02 (biểu mẫu 見積依頼書, không có tiền)**: giá trị ㈱テスト通信, 2025-12-9, GWクラウド; số lượng 3/3/3/1; tuỳ chọn 有/買取/―; ô chọn ☑☐■.

- Camelot: Hỏng nặng (người kiểm: không ra cặp nhãn → giá trị) — nhãn+giá trị cùng dòng, đủ; ô chọn ra ký tự rời.
- pdfplumber: Hỏng nặng (như Camelot).
- MinerU: Hỏng nặng — mục 3, 5, 6, 7, 12 chỉ còn nhãn, mất ㈱テスト通信, 2025-12-9, GWクラウド; mục 29–43 mất mọi giá trị tuỳ chọn.
- Paddle: Hỏng nặng — mục 4 và 16 thay bằng ảnh; mất giá trị tuỳ chọn.
- PP-St: Hỏng nặng — nửa trên thành ảnh; mất phần 端末 và tuỳ chọn.
- Yomi: Hỏng nặng (người kiểm) — mỗi chữ một mục (2–98), nhãn rời giá trị, đủ giá trị.
- Hunyuan: Hỏng nặng (người kiểm) — đủ giá trị; mất trạng thái ô chọn.
- Qwen: Tốt — bảng nhãn–giá trị đủ, giữ ☑☐■.
- Gemma: Tốt (người kiểm) — đủ, header tự đặt ("値1/値2/値3").


**E03**: giống E01; 初期 ¥455,000 / ¥45,500 / ¥500,500; 工事費 内訳 ¥232,000.

- Camelot: Tốt (mục 14–21 chữ lặp trộn số trái/phải). MinerU: Tốt. Paddle: Tốt. Yomi: Tốt. Gemma: Tốt.
- pdfplumber: Sửa nhẹ — cả trang 1 bảng.
- PP-St: Sửa nhẹ — bảng tiền đủ; mất chữ; con dấu thành ảnh.
- Hunyuan: Hỏng nặng — mục 17 dòng 16 bịa ¥1,600 dưới "オプション料小計" (trang trống), mất dòng プロバイダー月額料【固定IP】; mục 19 dòng 18 lệch cột.
- Qwen: Sửa nhẹ — mục 6 dòng 2 ¥500,500 ở cột 6 không header.

### 10 báo giá thật (2)


**E04**: 5 bảng; (3) 機器 trái 小計 ¥48,000 + (4) 工事 phải 小計 ¥415,800, khung riêng, cạnh nhau; 御見積 ¥463,800 / ¥46,380 / ¥510,180; 合計 ¥463,800.

- Camelot: Sửa nhẹ — mục 7 dòng 6 ô "¥4,800 ¥30,780" (合計 dính VPS); mục 12 gộp (3)+(4).
- pdfplumber: Sửa nhẹ (gần hỏng) — cả trang 1 bảng (41 dòng); dòng 22 dồn 2 hạng mục, ¥87,000 ở dòng 23 không nhãn.
- MinerU: Sửa nhẹ — mục 15 gộp (3)+(4); mọi số đúng dòng, đúng cột.
- Paddle: Sửa nhẹ — mục 23 gộp (3)+(4)+(5); dòng 20 ¥415,800 và dòng 21 ¥463,800 ở cột 数量.
- PP-St: Hỏng nặng — mục 12 dòng 5,6 mất thành tiền; dòng 20 合計 mất ¥463,800.
- Yomi: Sửa nhẹ — tách đúng (3) mục 25, (4) mục 32; bảng 合計 cuối rã thành chữ (¥463,800 mục 33, 合計 mục 34).
- Hunyuan: Hỏng nặng — mục 17 gộp; mất hẳn ¥21,000, ¥6,000, ¥32,000, ¥42,000; dòng 19–20 ¥48,000, ¥415,800 ở cột 6.
- Qwen: Tốt — 5 bảng tách riêng. Gemma: Tốt — 5 bảng tách riêng.
- Notes: user's notes confirmed; Hunyuan nặng hơn ghi chú (mất 4 số). Hai khung riêng trên trang → Qwen, Gemma, Yomi tách đúng.


**E05**: 4 bảng; (3) 月額 trái, (4) 初期 phải.

- Camelot: Sửa nhẹ — 4 bảng đúng nhưng mục 12–17 lặp chữ chứa số (nguy cơ cộng trùng).
- pdfplumber: Sửa nhẹ — cả trang 1 bảng.
- MinerU: Tốt. Paddle: Tốt (bảng rác từ con dấu mục 9). PP-St: Tốt. Yomi: Tốt. Qwen: Tốt.
- Hunyuan: Sửa nhẹ — mục 18 nhãn và số tách 2 dòng (6/7, 17/18); dòng 23 ¥0 ở cột 単価.
- Gemma: Sửa nhẹ — mục 10, 11 header dọc 4 dòng.


**E06**: 4 bảng; đường kẻ dọc suốt mép trái; (3) 月額 trái có ¥-500, (4) 初期 phải 内訳 ¥203,800 / ¥184,000.

- Camelot: Sửa nhẹ — mục 1 cả trang 1 bảng; mục 2 lặp lại bảng (4).
- pdfplumber: Sửa nhẹ — cả trang 1 bảng.
- MinerU: Sửa nhẹ — mục 4 cả trang 1 bảng (tên khách → 備考); bên phải lệch xuống 1 dòng (tiêu đề ◎初期費用 dòng 11 cột 6); đủ số.
- Paddle: Sửa nhẹ — mục 6 gộp (3)+(4)+備考.
- PP-St: Hỏng nặng — mục 5 dòng 23 mất ¥1,100; dòng 20 mất ¥0; dòng 22 ¥-500 ở cột 数量; dòng 9 "¥1,600 1 ¥1,60".
- Yomi: Tốt. Qwen: Tốt.
- Hunyuan: Sửa nhẹ — tách được bảng; mục 19 dòng 26 ¥1,100 ở cột 単価; mục 21 dòng 22 ¥184,000 ở cột 1.
- Gemma: Sửa nhẹ — header dọc mục 8–10.


**E09**: trang 1 + trang 2 trắng. 月額 合計 ¥23,700; 御見積 ¥1,385,800 / ¥138,580 / ¥1,524,380; 機器 小計 ¥664,800 trái, 工事 小計 ¥721,000 phải; 合計 ¥1,385,800.

- Camelot: Sửa nhẹ — mục 13 gộp; mục 8 dòng 6 "合計" dính tên hàng, ¥23,700 dòng 7 không nhãn.
- pdfplumber: Sửa nhẹ (gần hỏng) — cả trang 1 bảng; đơn giá 工事 bị cắt chữ số cuối ("¥44,00" + "0 1" dòng 18).
- MinerU: Hỏng nhẹ — mục 11 gộp; trang 2 câu tự mô tả "The image provided is completely blank…".
- Paddle: Sửa nhẹ — mục 19 gộp; đủ bảng, đủ số (ghi chú "Paddle thiếu bảng" là nhầm tab → PP-Structure).
- PP-St: Hỏng nặng — chỉ còn bảng 月額; mất 御見積 ¥1,385,800, 消費税, 税込, cả bảng 機器 và 工事, 合計.
- Yomi: Sửa nhẹ — bảng cắt lộn xộn (mục 22, 24, 28); 合計 rời.
- Hunyuan: Hỏng nặng — mất bảng cuối 合計 ¥1,385,800 và 備考; trang 2 bịa "The author's signature is here."
- Qwen: Tốt — tách mục 16 (機器), 17 (工事). Gemma: Tốt — tách mục 10, 11.


**E10**: 機器 4 khối A–D 小計 ¥598,600; 工事 小計 ¥1,476,000; 御見積 ¥2,074,600 / ¥207,460 / ¥2,282,060.

- Camelot: Sửa nhẹ — mục 13 gộp; số lượng dồn ("11" dòng 10, dòng 11 trống).
- pdfplumber: Sửa nhẹ (gần hỏng) — cả trang 1 bảng; dòng 20 ô 金額 dồn 3 số.
- MinerU: Sửa nhẹ — mục 12 gộp; mục 4 tiêu đề nhầm "◎工事・設定代金 内訳".
- Paddle: Hỏng nặng — mục 13 dòng 4 VPS ¥9,800 (trang ¥9,600); mục 17 gộp.
- PP-St: Hỏng nặng — mất 消費税 ¥207,460, 税込 ¥2,282,060, ¥144,000, ¥63,000; dòng 28 "¥06,000" (trang ¥96,000).
- Yomi: Sửa nhẹ — mục 22 gộp; 合計 rời.
- Hunyuan: Hỏng nặng — mục 30 dòng 25 mất 小計 ¥598,600 và ¥1,476,000; dòng 26 mất 合計 ¥2,074,600; dòng "合計" bịa (dòng 12, 24).
- Qwen: Sửa nhẹ — mục 12 gộp. Gemma: Sửa nhẹ — mục 10 gộp.
- Notes: ghi chú "598,000" sai → đúng là ¥598,600.

### 10 báo giá thật (3)


**E07**: 5 bảng; (3) 機器代金 trái + (4) 工事 phải cạnh nhau, dải xanh ■弊社DC側/■お客様宅内 chạy ngang. 御見積 ¥308,800 / 消費税 ¥30,880 / 税込 ¥339,680; 小計 ¥32,000, ¥276,800.

- Camelot: Sửa nhẹ — mục 12 gộp trái+phải; mục 7 合計 dòng 5, ¥10,180 dòng 6.
- pdfplumber: Hỏng nặng — cả trang 1 bảng (mục 1, 38×18); dòng 20 đơn giá ¥32,000 thành "¥32,00" ("0 1" ở ô số lượng).
- MinerU: Sửa nhẹ — mục 15 gộp trái+phải; còn lại đúng, đủ số.
- PaddleOCR-VL: Sửa nhẹ — mục 18 gộp + nuốt dải 合計 (dòng 19); ¥32,000 ở cột 数量 (dòng 18), ¥308,800 cột 数量 (dòng 19).
- PP-Structure: Hỏng nặng — mục 2 bảng vụn 31 cột; mất ¥339,680 税込金額; chữ bịa "销","费 记".
- YomiToku: Sửa nhẹ — mục 24 gộp; dải 合計 rã thành chữ rời (mục 25/28/30).
- HunyuanOCR: Hỏng nặng — mất 小計 ¥276,800; mục 19 tên hạng mục phải không có số, mục 21 lặp lại; mục 23 dòng 17 ¥32,000 ở cột 数量.
- Qwen: Sửa nhẹ — mục 11 gộp; dải ■弊社DC側 dồn chung dòng ¥29,800.
- Gemma: Sửa nhẹ (gần Tốt) — tách đúng 2 bảng (mục 10, 11); mục 10 dòng 6 メーカー trống, dồn vào 品名.
- Notes user: confirmed gộp ở MinerU/Camelot/Paddle; Hunyuan mục 19 lệch ô.


**E08**: 5 bảng; 月額 13 dòng có giảm giá ¥-500, ¥-1,600, 合計 ¥36,200; 御見積 ¥1,011,800 / 消費税 ¥101,180 / 税込 ¥1,112,980; 機器 trái 小計 ¥499,800; 工事 phải 小計 ¥512,000; dải A:弊社DC, B:本社.

- Camelot: Sửa nhẹ — mục 11 gộp; dấu âm còn.
- pdfplumber: Sửa nhẹ (rất tệ) — cả trang 1 bảng; dòng 30 ô 金額 dồn 5 số, ô 内容 dồn 6 nhãn; dòng 31–35 số không nhãn (¥32,000 dòng 35 tách khỏi 下見工事費A); dòng 19 nhãn 税込金額 cắt đôi.
- MinerU: Sửa nhẹ — mục 12 gộp; mục 13 dồn 備考 vào bảng 合計; mất chữ tên công ty, 所属/担当 (không phải số).
- PaddleOCR-VL: Sửa nhẹ — mục 18 gộp; mục 19 dồn 備考; chữ Trung giản thể "初期费用 合计" mục 13.
- PP-Structure: Hỏng nặng — mất hẳn 2 bảng 機器/工事 (mục 9 rác "025","现金"), mất ¥499,800, ¥512,000, ¥1,011,800 cuối; mục 8 nhãn bịa "艦 否 凶 院".
- YomiToku: Sửa nhẹ — tách được 2 bảng (mục 28, 32); dải 合計 rã (mục 30/33/34); chữ đầu trang sai "責社".
- HunyuanOCR: Hỏng nặng — mất hẳn bảng 工事・設定代金 (không có ¥44,000…, 小計 ¥512,000); mục 19 dòng 20 "合計" thiếu ¥1,011,800; mục 14 dòng 11–15 lệch cột (¥36,200 ở cột 単価).
- Qwen: Sửa nhẹ — mục 12 gộp; dải A/B dồn chung dòng ¥44,000, ¥42,000; mục 13 bảng chỉ có tiêu đề chứa ¥1,011,800.
- Gemma: Sửa nhẹ (tốt nhất) — tách đúng 2 bảng (mục 10, 11); mục 10 mất cột メーカー; dòng 6 "TEST-ASTA-004" (trang: TEST-ATA-004).
- Notes user: Paddle "thiếu bảng nghiêm trọng" KHÔNG đúng — Paddle đủ bảng, chỉ gộp. YomiToku cũng tách được bảng.

### File mẫu (1)


**Basic**: 御見積 ¥81,500; bảng 3 dòng 5,500/22,000/54,000; 合計 81,500, 10%対象 27,500, 8%対象 54,000. Gemma không chạy.

- Camelot: Sửa nhẹ — mục 9 dòng 2 dồn 3 dòng hàng vào 1 hàng ("5,500 22,000 54,000" chung ô); mục 9 dòng 3 dồn nhãn 10%/8%対象 → 27,500 (dòng 4), 54,000 (dòng 5) tách khỏi nhãn.
- pdfplumber: Hỏng nặng — mục 9: dòng 3 mất 5,500; dòng 6 mất 54,000; dòng 33/35/37 mất 合計 81,500, 27,500, 54,000.
- MinerU: Sửa nhẹ — bảng mục 17 đúng, đủ, có tổng; nhãn 御見積金額 (mục 8) tách khỏi ¥81,500 (mục 9).
- Paddle: Hỏng nặng — bảng mục 16 dừng dòng 6, mất khối tổng 81,500/27,500/54,000.
- PP-St: Hỏng nặng — mất 御見積金額 ¥81,500.
- Yomi: Sửa nhẹ — nhãn tách khỏi giá trị (mục 11/12).
- Hunyuan: Sửa nhẹ — bảng 43 dòng (trang ~20); khối tổng ra chữ mục 20–22; mục 12 đọc con dấu thành "株式会社マネーフォワード".
- Qwen: Sửa nhẹ — khối tổng ra chữ mục 9.


**construction_estimate_discount_available**: 見積金額 ¥4,730,000; 1,000,000/500,000/3,000,000; 値引額合計 ¥-200,000, 合計 ¥4,300,000, 消費税 ¥430,000.

- Camelot: Sửa nhẹ — mục 7 dòng 4 ô 金額 trống, ¥3,000,000 dồn sang 備考; mục 5–6 lặp chữ.
- pdfplumber: Sửa nhẹ — 見積金額 dính vào chữ mục 2.
- MinerU: Sửa nhẹ — cả trang 1 bảng (mục 1); mất cột 備考 (値引き5万円/15万円); tiền đủ.
- Paddle: Hỏng nặng — mất 見積金額 ¥4,730,000.
- PP-St: Hỏng nặng — mục 5 dòng 7 mất ¥1,000,000; dòng 21 mất ¥-200,000.
- Yomi: Tốt. Hunyuan: Sửa nhẹ — mục 5 gộp 3 bảng. Qwen: Tốt.


**construction_estimate_with_cost_calculation**: 見積金額 ¥4,235,000; 6 hạng mục; 合計 ¥3,850,000, 消費税 ¥385,000.

- Camelot: Sửa nhẹ — lặp chữ mục 5–6. pdfplumber: Sửa nhẹ — 見積金額 dính chữ mục 2.
- MinerU: Sửa nhẹ — mục 5 gộp 見積金額 + bảng thông tin + công ty + hạng mục thành 1 bảng; tiền đủ.
- Paddle: Sửa nhẹ — mục 6 gộp; chữ sai 單佰.
- PP-St: Hỏng nặng — mục 5 mất 合計 ¥3,850,000, 消費税 ¥385,000.
- Yomi: Tốt. Qwen: Tốt.
- Hunyuan: Hỏng nặng — mục 5 dòng 1 mất ¥4,235,000; mục 6 nhãn và số tách dòng (合計 dòng 18, số dòng 19).


**estimate-of-construction**: 金額 ¥1,769,845; 8 hạng mục + 8 dòng ¥0; 小計 ¥1,608,950, 消費税 ¥160,895, 税込 ¥1,769,845.

- Camelot: Sửa nhẹ — cột No. trống, số thứ tự dồn vào 名称; mục 10 dòng 3/6/9 dồn 名称+摘要+数量 vào 1 ô.
- pdfplumber: Sửa nhẹ — mục 10 dòng 2–9 chữ 摘要 dính số lượng ("生 1", "立 42").
- MinerU: Hỏng nhẹ — mục 14 có 9 dòng ¥0 (trang 8): thừa 1 dòng ¥0 trống; tiền và tổng đúng.
- Paddle: Sửa nhẹ — mục 16 dòng 18–20 lệch cột nhãn.
- PP-St: Hỏng nặng — mục 18 dòng 2–9 mất toàn bộ 数量 và 単位; dòng 18 dồn 3 tổng vào 1 hàng.
- Yomi: Tốt.
- Hunyuan: Hỏng nhẹ — mục 12 có 15 dòng ¥0 (trang 8): thừa 7 dòng ¥0 trống; khối tổng ra <footer> mục 13.
- Qwen: Hỏng nhẹ — tiền đúng chỗ; chữ 摘要 bị cắt trên trang được tự viết tiếp (dòng 3, dòng 5).
- Tổng nhóm: Yomi, Qwen ổn nhất; PP-St Hỏng nặng 4/4; Paddle mất tổng/見積金額 2/4; Hunyuan Hỏng nặng 2/4.

### File mẫu (2)


**statutory_welfare**: 1 bảng; 合計金額 ¥1,174,883.

- Camelot Tốt; pdfplumber Tốt; MinerU Tốt; Paddle Tốt; Yomi Tốt ("\" thay ¥); Qwen Tốt.
- PP-St Sửa nhẹ — mục 8 dòng 20 ¥1,174,883 ở cột thừa 6. Hunyuan Sửa nhẹ — dòng rác ":--".


**estimate_template1_1**: bảng 8 dòng; 合計 286,200; 10% 178,200; 8% 108,000; 御見積 ¥286,200.

- Camelot: Sửa nhẹ — mục 2 gộp đầu trang với bảng hàng.
- pdfplumber: Hỏng nặng — không có bảng; bảng hàng thành đoạn chữ mục 10; 286,200 tách khỏi nhãn.
- MinerU: Sửa nhẹ — mục 11 gộp bảng hàng + khối tổng, xen 10 dòng rỗng; đủ số.
- Paddle: Hỏng nặng — mục 12 dòng 3 mất số lượng 10 ("※" ở cột 数量).
- PP-St: Hỏng nặng — mục 11 mất dòng USBメモリ 11,000; khối tổng mục 14 thiếu 286,200.
- Yomi: Hỏng nặng — mục 10 御見積金額 "¥286.200" (chấm thay phẩy).
- Hunyuan: Hỏng nặng — không có bảng, 62 khối chữ rời.
- Qwen: Sửa nhẹ — mục 5 dòng 3 lệch phải 1 cột.


**r4_02_quote_borderless**: bảng không kẻ 13 dòng, dòng 14 âm -30,000; 小計 2,123,400; 出精値引 -50,000; 合計 2,280,740.

- Camelot: Sửa nhẹ — No dính 品番, 数量 dính 単位, tiêu đề lệch cột; khối tổng là chữ, đủ.
- pdfplumber: Hỏng nặng — không có bảng, mỗi dòng 1 khối chữ.
- MinerU: Sửa nhẹ — mục 16 cột No rỗng, "1 FG-700" dính; đủ số, có dấu âm.
- Paddle: Sửa nhẹ — mất cả cột 品名・仕様 13 dòng (mất chữ, không khôi phục được).
- PP-St: Hỏng nặng — mất toàn bộ khối tổng (2,123,400 … 2,280,740).
- Yomi: Sửa nhẹ — tiêu đề dồn 1 ô, lệch cột.
- Hunyuan: Hỏng nặng — không có bảng; tên hàng tách khỏi số; mục 40 thiếu thành tiền -30,000; mất khối người gửi.
- Qwen: Tốt.


**r4_03_price_ruled**: 2 trang ngang; bảng giá 12 dòng; bảng tham khảo 6 dòng 小計 472,800.

- Camelot: Sửa nhẹ — 税込 dính 単位 ("217,800 台"); bảng tham khảo tách riêng.
- pdfplumber, MinerU: Sửa nhẹ — cả trang 1 bảng (bảng giá + ghi chú + bảng tham khảo, mục 1 dòng 26–34); đủ số.
- Paddle: Sửa nhẹ — gộp 1 bảng; chữ sai 扉→屏; trang 2 mất dòng ghi chú.
- PP-St: Hỏng nặng — mất cột 原価率, mất 31,000, 58,000, 42,000, 小計 472,800.
- Yomi: Hỏng nặng — mục 8 dòng 3 ※3 đọc "¥28,000" (trang ¥228,000); bảng giá tách 3 mảnh.
- Hunyuan: Hỏng nặng — bảng tham khảo cắt từ dòng 30: mất 42,000, 6,800, 38,000, 60,000, 小計 472,800.
- Qwen: Sửa nhẹ — bảng và số đúng; chữ trang 2 nằm ở trang 1 mục 5.


**r4_04_two_column**: chữ 2 cột, không bảng, không tiền.

- Camelot: Sửa nhẹ — trộn dòng hai cột (trang 1 mục 17–19); trang 2 bịa bảng 10×2.
- pdfplumber: Sửa nhẹ — trộn dòng hai cột.
- MinerU, Paddle, PP-St, Yomi, Hunyuan: Tốt.
- Qwen: Sửa nhẹ — chữ trang 2 nằm ở trang 1.

### File scan

- Camelot/pdfplumber/Gemma: không chạy trên cả 7 file scan.

**h01_scan_skew (nghiêng)**: 金額 ¥1,769,845; 8 dòng hàng + 8 dòng ¥0; 小計 ¥1,608,950 …

- MinerU: Hỏng nhẹ — mục 14 thừa 1 dòng ¥0 (9 so với 8); mất tên khách 青空商事株式会社; tiền đúng.
- Paddle: Sửa nhẹ — nhãn tổng lệch cột. PP-St: Hỏng nặng — mục 18 mất 数量 "1" và 単位 "式" ở dòng 2, 8, 9. Yomi: Sửa nhẹ — 5 ô ¥0 rơi khỏi bảng.
- Hunyuan: Hỏng nhẹ — mục 16 thừa 9 dòng ¥0 trống (17 so với 8); tiền đúng.
- Qwen: Hỏng nhẹ — tự điền chữ 摘要 bị cắt trên trang ("壁・天井材撤去処分"); tiền đúng.

**h02_fax_bw (FAX)**: 見積金額 ¥4,730,000; 3 dòng hàng; 値引額合計 ¥200,000 (TRÊN TRANG KHÔNG CÓ DẤU TRỪ), 合計 ¥4,300,000, 消費税 ¥430,000.

- MinerU: Sửa nhẹ — mục 4 gộp 見積金額 + thông tin + nhà thầu + bảng chính; tiền đủ.
- Paddle: Hỏng nặng — mất 見積金額 ¥4,730,000. PP-St: Hỏng nặng — ô 工期 thành "1 式", 3 dòng tổng nhồi 1 dòng.
- Yomi: Sửa nhẹ — nhãn tách giá trị. Hunyuan: Hỏng nặng — mục 11 lưới trống 17×22; mất 値引額合計, 合計 ¥4,300,000, 消費税 ¥430,000.
- Qwen: Tốt.

**h03_photo (ảnh chụp méo)**: 見積金額 ¥1,174,883.

- MinerU: Hỏng nhẹ — mất ô 見積金額 (số vẫn ở 合計金額 mục 7 dòng 20).
- Paddle: Sửa nhẹ. PP-St: Hỏng nhẹ — mất ô 見積金額. Hunyuan: Sửa nhẹ — ¥995,000 mất nhãn 小計.
- Yomi: Hỏng nặng — bảng mục 8 vỡ, dòng 労務費 mang số 材料費; 合計金額 không có giá trị.
- Qwen: Tốt.

**h04_lowres_100dpi**: 見積金額 ¥4,235,000; 合計 ¥3,850,000, 消費税 ¥385,000.

- MinerU: Sửa nhẹ — mục 5 gộp; 〒 đọc thành "¥000-0000".
- Paddle: Hỏng nặng — mất 見積金額 ¥4,235,000; tiêu đề chữ Trung "项目","单佃".
- PP-St: Hỏng nặng — mất 合計 ¥3,850,000, 消費税 ¥385,000; "V400.000".
- Yomi: Tốt. Hunyuan: Sửa nhẹ. Qwen: Tốt.

**h12_fax_handwriting (注文書 viết tay)**: 5 dòng; 数量 dòng 1 "4" gạch sửa "6"; tổng 928,000.

- MinerU: Hỏng nặng — mất tổng 928,000; 数量 dòng 1 đúng 6.
- Paddle: Hỏng nặng — mất 928,000; 数量 "46". PP-St: Hỏng nặng — mất cột No, 品名, mất 928,000.
- Yomi: Hỏng nặng — mục 11 dòng 8 thừa số 180,000; No sai.
- Hunyuan: Hỏng nặng — mất 928,000; bịa địa chỉ "本町3-1-1".
- Qwen: Hỏng nhẹ — tiền đủ, có 928,000; bịa địa chỉ "本町5-10-6", tên con dấu "有限会社やまびこ建設".

**r5_03_quote_scan (bảng không kẻ)**: 御見積 ¥2,280,740; dòng 14 -30,000; 小計 2,123,400 … 合計 2,280,740.

- MinerU: Sửa nhẹ — No dồn 品番, 数量 dồn 単位; tiền đủ, giữ dấu trừ.
- Paddle: Sửa nhẹ. Yomi: Sửa nhẹ — cột lệch, 単価 dưới tiêu đề 金額.
- PP-St: Hỏng nặng — mất 5 dòng tổng; dòng lệch (電気錠工事 mang số 114,000).
- Hunyuan: Hỏng nặng — không có bảng; mục 39 mất một -30,000.
- Qwen: Tốt.

**r5_02_leave_form_scan (đơn xin nghỉ, không tiền)**: 

- MinerU: Sửa nhẹ — gộp 3 bảng; mất tên dấu 大西; giữ ☑.
- Paddle: Sửa nhẹ. PP-St: Hỏng nặng — mất ô duyệt, mất ☑, mất "5" trong 5日間.
- Yomi: Hỏng nặng — mất toàn bộ dấu tick. Hunyuan: Hỏng nặng — mất ô duyệt. Qwen: Sửa nhẹ.

### File khó khác


**h05_rotated90**: bảng 8 dòng; 合計 286,200; 御見積 ¥286,200.

- Camelot: Sửa nhẹ — đọc được trang xoay; mục 1 gộp đầu trang + bảng. pdfplumber: Hỏng nặng — không bảng, số dính nhãn sai ("77,000品目").
- MinerU: Tốt (¥ thành "≠"). Paddle: Hỏng nặng — mục 9 mất số lượng 10, mất 16,500, 26,400.
- PP-St: Hỏng nặng — mất dòng USBメモリ 11,000, thiếu 合計 286,200. Yomi: Hỏng nặng — không bảng, 880 đọc "088".
- Hunyuan: Hỏng nặng — không bảng, mất toàn bộ số lượng, mất 御見積金額 ¥286,200. Qwen: Tốt.

**h06_mixed_text_and_scan**: 3 trang, trang 2 là ảnh quét.

- Camelot: Hỏng nặng — trang 2 trống (mất cả trang quét); trang 1 mục 7 dòng 4 ¥3,000,000 ở cột 備考. pdfplumber: Hỏng nặng — trang 2 trống.
- MinerU: Sửa nhẹ — đủ tiền 3 trang; trang 1 mục 1, trang 2 mục 5 gộp bảng.
- Paddle: Hỏng nặng — trang 1 mất 見積金額 ¥4,730,000. PP-St: Hỏng nặng — mất ¥1,000,000, ¥-200,000, 合計 ¥3,850,000.
- Yomi: Sửa nhẹ. Hunyuan: Sửa nhẹ — trang 2 ¥3,850,000 ở cột 数量. Qwen: Sửa nhẹ — nội dung 3 trang dồn vào trang 1.

**h07_wrong_text_layer**: ảnh ¥1,769,845, ¥285,600 ×2, 小計 ¥1,608,950; lớp chữ ẩn sai ¥1,987,645, ¥258,600, ¥1,806,950.

- Camelot: Hỏng nặng — tin lớp chữ sai: mục 7 ¥1,987,645, mục 8 ¥258,600 ×2, mục 9 ¥1,806,950. pdfplumber: Hỏng nặng — cùng số sai.
- MinerU: Hỏng nhẹ — số đúng hết; mục 18 thừa 1 dòng ¥0. Paddle: Sửa nhẹ. PP-St: Hỏng nặng — mục 18 dòng 20 税込金額 trống; mất 数量.
- Yomi: Tốt. Hunyuan: Hỏng nhẹ — 17 dòng ¥0 (trang 8). Qwen: Hỏng nhẹ — tự viết tiếp 摘要 bị cắt ("完了清掃および廃材処分").

**h08_watermark_seal**: số như h07 (đúng); chữ chìm + con dấu.

- Camelot: Sửa nhẹ. pdfplumber: Sửa nhẹ — ký tự chữ chìm chen vào ô ("秘","外","社").
- MinerU: Hỏng nhẹ — thừa 1 dòng ¥0; chữ dấu vào 備考. Paddle: Hỏng nhẹ — thiếu 1 dòng ¥0.
- PP-St: Hỏng nặng — mất tên hàng, 数量; "¥1,608, 950". Yomi: Sửa nhẹ — "¥160 895" (định dạng hỏng).
- Hunyuan: Hỏng nặng — mất 小計 ¥1,608,950 và 消費税 ¥160,895. Qwen: Hỏng nhẹ — tự viết 摘要.

**h09_vertical_kanji**: số viết kanji (金八万五千円…). Không bộ nào đổi ra chữ số.

- Camelot, pdfplumber: Hỏng nặng — đọc ngang, ký tự xáo trộn. MinerU, Paddle, PP-St, Yomi, Hunyuan: Sửa nhẹ (đủ 6 số kanji). Qwen: Sửa nhẹ — duy nhất dựng thành bảng.

**h11_fonts_not_embedded**: 12 trang quy chế, bảng ở trang 2, 11, 12; không tiền.

- Camelot: Sửa nhẹ. pdfplumber: Hỏng nặng — mục lục mất bảng; trang 12 mất cột. MinerU: Tốt. Paddle: Hỏng nặng — mục lục thành khối chữ.
- PP-St: Tốt. Yomi: Tốt. Hunyuan: Sửa nhẹ. Qwen: Hỏng nặng — mọi trang "（空白ページ）", mất toàn bộ tài liệu.

## Các ghi chú cũ được sửa sau khi soi

- **h02_fax_bw, MinerU "mất dấu trừ":** sai. Trên trang gốc, dòng 値引額合計 in ¥200,000 không có dấu trừ.
- **Estimate_10, HunyuanOCR mất tiểu kế "598,000":** giá trị đúng trên trang là ¥598,600.
- **Estimate_08, 09 "PaddleOCR-VL sai nghiêm trọng, thiếu bảng":** tab PaddleOCR-VL đủ bảng và đủ số (chỉ gộp bảng); bên mất bảng là PP-Structure và HunyuanOCR.
- **Estimate_09 "chỉ Gemma tách được bảng":** Qwen cũng tách đúng.
- **Estimate_04 HunyuanOCR "dòng 10 sai lệch":** nặng hơn ghi chú: mất hẳn ¥21,000, ¥6,000, ¥32,000, ¥42,000.
- Các ghi chú về Docling không kiểm được (Docling đã bỏ khỏi giao diện).

## Giới hạn

- Số dev; 10 báo giá cùng một nguồn; chỉ 7 file scan, phần lớn tạo từ vài file gốc.
- Soi bằng mắt, mỗi công nghệ một lần chạy; có thể sót lỗi nhỏ. Kết quả cuối phải đo trên bộ file mới, rubric viết trước, người khác chấm.
