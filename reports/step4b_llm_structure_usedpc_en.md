# Bước 4b: Chấm đề xuất bố cục của LLM (`ingest/structure.py`) trên 5 sheet usedpc_en

Dữ liệu: `out/structure/*.json` (mỗi sheet 1 lần chạy LLM), đối chiếu `data/_answer_key/usedpc_en/answer_key.md` và file gốc. So với parser luật ở `reports/step4_excel_usedpc_en_eval.md`. Không sửa code, không chạy lại LLM.

Cách chấm: (1) mỗi bảng đúng vùng; (2) mỗi bảng 1 điểm dòng header (số dòng trên sheet) + 1 điểm tên cột; (3) dòng section / tổng / thuế dưới tổng; (4) cặp nhãn–giá trị; (5) quy tắc viết bằng chữ: **tìm thấy** · **about_range đúng bảng**. "+n sai" = dòng đặc biệt LLM tự đặt sai.

## Bảng điểm

| Sheet | 1. Vùng bảng | 2. Header + tên cột | 3. Dòng đặc biệt | 4. Cặp nhãn–giá trị | 5. Quy tắc (tìm · gắn) |
|---|---|---|---|---|---|
| Buyback `Laptops` | 0/2 | 2/4 | 3/4 (+1 sai) | – | 0/2 · 0/2 |
| Price list `Laptops` | 1/1 | 2/2 | 0/4 | – | 5/5 · 0/5 |
| `Options & Services` | 0/4 | 4/8 | – (không có) | – | 1/4 · 1/4 |
| Buyback `Calculator` | 0/1 | 0/1 | 2/4 (+1 sai) | 6/10 | 1/1 · 0/1 |
| Hartwell `Quote` | 0/1 | 1/2 | 3/4 (+2 sai) | 8/8 | 5/5 · 0/5 |
| **Tổng** | **1/9** | **9/17** | **8/16 (+4 sai)** | **14/18** | **12/17 · 1/17** |

Ghi chú: Calculator theo key là một form B3:D15 không header; dòng đặc biệt chấm theo nghĩa (7 nhóm khấu trừ, 12 offer, 14 bonus, 15 tổng). Hartwell: view không hiện dòng 22–33 (công thức trả về `""`) nên LLM không thể thấy bảng kéo tới 33.

## LLM sai: code bắt được / code bỏ sót

| Sheet | Lỗi LLM | Code `checks` |
|---|---|---|
| Buyback Laptops | Gộp 2 bảng cạnh nhau (A:H và J:M, cách bởi cột I trống) thành A4:M25 | **bỏ sót** |
| Buyback Laptops | Cột D–G đều tên "Offer by condition" (mất A/B/C/Not working ở dòng 5); dòng 5 của J:M là dữ liệu nhưng thành header | **bỏ sót** (tên nằm trong ô header nên qua) |
| Buyback Laptops | Section dòng 3 (nằm ngoài vùng) | bắt được (ERROR) |
| Buyback Laptops | Thiếu section dòng 6; J14 (quy tắc) nằm trong bảng, không đánh dấu | **bỏ sót** |
| Buyback Laptops | A1, A2 (quy tắc hiệu lực), J3 không thuộc vùng nào | bắt được (WARN) |
| Price list Laptops | Vùng free_text A2:L32 phủ lên cả bảng | bắt được (WARN overlap) |
| Price list Laptops | Không đánh dấu section 6/14/20/25 (dòng gộp B:L, in đậm) | **bỏ sót** |
| Options | header_rows = [1] (số tương đối) ở 2 bảng | bắt được (ERROR) |
| Options | Dòng header 4 và 16 bị đưa vào vùng `title` (B3:L4, B15:L16) | **bỏ sót** |
| Options | Gộp 2 cặp bảng cạnh nhau (B5:L11, B17:L22, cột G trống ở giữa) | **bỏ sót** |
| Options | H13 không thuộc vùng nào | bắt được (WARN) |
| Options | H20, H21 (quy tắc giao hàng) nằm trong bảng, không đánh dấu | **bỏ sót** |
| Options, Buyback L | `what_it_is` sai ngôn ngữ (tiếng Đức, "表") | **bỏ sót** |
| Calculator | Form bị cắt 3 khối; "Deductions:" và "Offer" (dòng 12) thành header; tên cột rỗng; dòng 13 (ô nhập) thành section | **bỏ sót** (checks chỉ báo OK) |
| Hartwell | header_rows [1] ở bảng hàng, [0] ở khối tổng | bắt được (ERROR) |
| Hartwell | Bảng dừng ở 21, khối tổng F35:H37 tách thành "bảng" riêng → không kiểm được tổng | **bỏ sót** |
| Hartwell | Dòng 20 (giao hàng), 21 (dòng giảm giá) gán "adjustment dưới tổng"; dòng 36 VAT gán "total" thay vì thuế | **bỏ sót** |
| Hartwell | A1, E1:E3 (khối công ty/địa chỉ) không thuộc vùng nào | bắt được (WARN) |
| Tất cả | about_range rỗng cho quy tắc (16/17) | **bỏ sót** |

## Lỗi parser luật: LLM có sửa không?

| Lỗi parser | Sheet | LLM | Ghi chú |
|---|---|---|---|
| N1 (bảng cạnh nhau cao khác nhau → mất header) | Buyback Laptops | Một phần | Header 4–5 bảng trái đúng, nhưng gộp 2 bảng làm một (lỗi mới, nặng hơn) |
| N1 (khối kéo dài thừa) | Options H15:L22 | Không | Còn tệ hơn: gộp cả 2 bảng cạnh nhau |
| F4 (bảng bị dòng trống + section cắt, mất header) | Price list Laptops | **Có** | Một bảng B4:L26, header 4–5 đúng; nhưng section không được đánh dấu |
| N2 (quy tắc tiếng Anh không liên kết bảng / thành section) | Price list Laptops B29:B32 | Một phần | Tìm thấy, nhưng about_range rỗng, vùng phủ cả bảng |
| N2 | Options B12, H13, H20, H21 | Một phần | B12 có gắn bảng; H13 rơi khỏi vùng; H20/H21 vẫn nằm trong bảng |
| N2 | Buyback J14 | Không | Vẫn nằm trong bảng, không đánh dấu |
| N2 | Hartwell D38, B41:B44 | Một phần | Thành footnotes/free_text (không còn bảng giả), about_range rỗng |
| F2 (nhãn tổng lạ) | Hartwell F37 | **Có** | 37 = total; nhưng 36 VAT gán sai loại |
| F6 (form đọc thành bảng) | Hartwell A7:G10 | **Có** | 8/8 cặp đúng |
| F6 | Calculator | Một phần | B3:C5, B13:B15 thành cặp; B7:D10, dòng 12 vẫn là bảng có header sai; cắt 3 khối (parser 2) |
| N6 (khối chồng nhau) | Hartwell D35:D38 | **Có** | D38 là vùng riêng |
| N4 (danh sách không header) | – | – | Không có trong 5 sheet này |
| Lỗi mới | Hartwell | – | header_rows tương đối (parser đúng dòng 13); tổng tách khỏi bảng; dòng 20/21 gán sai |

## Kết luận

1. LLM giỏi đọc form nhãn–giá trị và header 2 dòng của một bảng đơn (sửa F4, F6, F2, N6), nhưng **gộp bảng cạnh nhau ở cả 2/2 sheet có bảng cạnh nhau**, gần như không đánh dấu section và không gắn quy tắc vào bảng (1/17). Vùng bảng đúng chỉ 1/9, kém parser luật.
2. Code checks chỉ bắt lỗi "hình thức" (dòng ngoài vùng, header không có chữ, ô bị bỏ sót); các lỗi nặng nhất (gộp bảng, header nằm trong title, sai loại dòng, about_range rỗng) đều lọt.
3. Sửa chung bằng code: (a) cột trống hoàn toàn bên trong vùng bảng, có chữ ở dòng header hai bên → ERROR "có thể là 2 bảng"; (b) header_rows nhỏ hơn dòng đầu vùng → ERROR, yêu cầu số dòng trên sheet; vùng title chứa dòng ≥3 ô in đậm → WARN "header bị lấy làm title"; (c) dòng gộp ngang cả bảng hoặc dòng chỉ có 1 ô chữ trong bảng mà không có trong special_rows → WARN; (d) free_text/footnotes có about_range rỗng → WARN; (e) khối tổng nằm riêng ngay dưới bảng → vẫn chạy kiểm tổng với bảng phía trên.
4. Sửa chung ở prompt/view: nói rõ "cột trống ngăn cách = bảng riêng", "header_rows là số dòng trên sheet", "tên cột con = tên header trên + tên dưới"; ví dụ trong prompt dùng tiếng Anh/trung tính (ví dụ 件名 có thể kéo `what_it_is` sang ngôn ngữ khác); view nên ghi một dòng tóm tắt cho dải ô công thức trả `""` (ví dụ `r22–r33: A:H công thức → ""`) để LLM thấy hết chiều cao bảng.
