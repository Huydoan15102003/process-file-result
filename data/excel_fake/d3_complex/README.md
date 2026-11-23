# Bộ Excel giả D3: cấu trúc phức tạp, đối tượng, nghĩa nằm trong định dạng

Sinh bằng `bench/make_excel_fake_d3.py` (dựa trên recorder của `bench/make_excel_fake.py`). **Dev**: do agent phát triển tạo (xem `data/_usage.md`). Đáp án của mỗi file ở `<tên file>.json`, ghi cùng lúc với file. Phần xlsxwriter không viết được (shape, nhóm shape, threaded comment, furigana) được thêm bằng sửa XML; pivot table do LibreOffice tạo qua UNO. Kiểm bằng `--check`: LibreOffice tính lại mọi công thức và so từng ô hiển thị; cấu trúc so bằng openpyxl và XML.

Ngày kế hoạch (`plan_days`): D2 = giá trị / kiểu / sheet cơ bản, D3 = cấu trúc phức tạp (ô gộp, nhiều bảng, header nhiều cấp, đối tượng), D4 = công thức, D5 = quan hệ.

## Mức độ khó

- **1** – Dễ: 1 sheet, 1 bảng bắt đầu từ A1, header 1 dòng, không ô gộp, kiểu dữ liệu đơn giản
- **2** – Trung bình: nhiều sheet / sheet ẩn, header không ở dòng 1, kiểu dữ liệu dễ đọc sai (ngày 和暦, số 0 ở đầu, %, bool), dòng/cột ẩn, công thức đơn giản hoặc khác sheet
- **3** – Khó: ô gộp, header nhiều cấp, nhiều bảng trong một sheet, công thức khác sheet / named range, comment
- **4** – Rất khó: bố cục 方眼紙, bảng nằm cạnh nhau trên cùng dòng, nội dung chỉ có trong text box / ảnh, vùng ngoài vùng in, công thức mảng, structured reference, công thức không lưu kết quả, ô lỗi

## Nơi đưa dữ liệu

- **DB**: Database (dữ liệu có cấu trúc)
- **RAG**: RAG (văn bản tra cứu)
- **Rules**: Rules (điều kiện / cách tính)
- **JSON**: Structured JSON (tài liệu: báo giá, hoá đơn)
- **ignore**: Không đưa vào (bản cũ, bảng phụ, dữ liệu nội bộ cần gắn cờ)

## Danh sách file

| File | Nhóm | Mức | Ngày | Nơi đưa | Sheet | Ô | Công thức | Bảng | Nội dung |
|---|---|---|---|---|---|---|---|---|---|
| `A3_農薬散布作業基準.xlsx` | Knowledge/Text | 3 | D3 | RAG (+ Rules) | 1 | 38 | 0 | 1 | Tiêu chuẩn phun thuốc BVTV: cột 区分 là ô gộp dọc viết chữ dọc (縦書き); ô gộp không đều (項目 gộp 2 dòng, 基準 gộp 3 cột hoặc 2 cột × 2 dòng, dòng 13–14 chia 2+1 cột); màu nền có chú giải ở dòng 2 (vàng = sửa đổi năm 2025, xám = khuyến nghị, không bắt buộc); 1 dòng gạch ngang = quy định đã bỏ (không có chú giải); 1 ghi chú (legacy note). |
| `A4_ホテル客室清掃マニュアル.xlsx` | Knowledge/Text | 4 | D3 | RAG | 1 | 38 | 1 | 1 | Sổ tay dọn phòng khách sạn: luồng công việc chỉ có trong shape (4 hình chữ nhật có chữ, 3 mũi tên connector, 1 mũi tên khối), 1 nhóm shape (2 hình chứa điều kiện bắt đầu); bảng bước có các bước con được nhóm dòng (outline) và thu gọn; 1 ô gộp chứa giá trị ở ô không phải trái-trên (tiêu chuẩn cũ bị che); logo là ảnh trôi (không theo ô), ảnh bố trí khăn gắn theo ô, ảnh mẫu giường đặt trong ô (Place in cell). |
| `B3_部品寸法検査記録.xlsx` | Structured | 3 | D3, D4 | DB | 1 | 131 | 20 | 1 | Hồ sơ kiểm tra kích thước linh kiện: header 3 cấp (寸法検査 → 外径 / 全長 → 測定1 / 測定2 / 平均; 外観検査 → 目視 → キズ / バリ), ロットNo / 検査日 / 検査者 gộp dọc 3 dòng; màu nền mang nghĩa có chú giải ở dòng 2 (vàng = cần đo lại, hồng = ngoài dung sai); cột 平均 là công thức AVERAGE; cố định khung tại C7. |
| `B4_生徒名簿_部活動.xlsx` | Structured | 4 | D3, D5 | DB | 1 | 87 | 0 | 2 | Danh sách học sinh và bảng câu lạc bộ đặt sát nhau trên cùng các dòng, KHÔNG có cột trống ở giữa (A:E và F:H); họ tên có furigana (phonetic run) ở cả hai bảng; 2 học sinh bị gạch ngang = đã chuyển trường (không có chú giải); số điện thoại là chữ. |
| `B5_ビル清掃_年間作業計画表.xlsx` | Structured | 3 | D3, D4 | DB | 1 | 168 | 26 | 2 | Kế hoạch vệ sinh toà nhà cả năm: header 2 tầng (上期 / 下期 gộp ngang trên 6 tháng; 大分類, 中分類, 作業内容, 頻度, 年間回数 gộp dọc 2 dòng); 大分類 gộp dọc lồng ngoài 中分類 gộp dọc, số dòng không đều, có nhóm chỉ 1 dòng (không gộp); ○ / ◎ là dữ liệu, chú giải ở dòng 2; bảng thứ 2 (giờ công theo tháng) xếp ngay dưới, dùng chung cột tháng nhưng header 1 tầng. |
| `C3_動物病院_診療明細書.xlsx` | Semi-structured | 3 | D3, D4 | JSON | 1 | 62 | 12 | 1 | Hoá đơn khám thú y: khối đầu gộp ô; bảng mục có 区分 gộp dọc và cột 金額 gộp E:F ở mỗi dòng; ô 合計 gộp E20:F20 có công thức ở E20 nhưng ô bị che F20 còn giữ một số tổng cũ (Excel không hiển thị); chữ đỏ = lưu ý cho chủ nuôi (không có chú giải). |
| `C4_設備定期点検見積書.xlsx` | Semi-structured | 4 | D3, D4, D5 | JSON | 1 | 89 | 19 | 2 | Báo giá kiểm tra định kỳ thiết bị nhà máy: bảng 作業費 (B:F) và 部品費 (G:J) nằm sát nhau trên cùng các dòng, KHÔNG có cột trống; cột A là nhãn gộp dọc viết chữ dọc; tên hạng mục 天井クレーン gộp 2 dòng có 2 dòng tiền; 金額 作業費 = 人数 × 時間 × 単価; tổng 2 bảng cộng lên ô 御見積金額 ở trên; print titles dòng 8–9, ngắt trang thủ công sau dòng 20, header/footer, vùng in. |
| `C5_オフィス移転_御見積書.xlsx` | Semi-structured | 4 | D3, D4, D5 | JSON | 1 | 152 | 44 | 2 | Báo giá chuyển văn phòng làm trên 方眼紙 (42 cột rộng 2.3 trong vùng in): mọi giá trị nằm trong khối gộp; bảng 什器・備品 (A:W) và bảng 作業・運搬 (Y:AP) dùng chung dòng, mỗi bản ghi cao 2 dòng; dòng tên nhóm (A：本社 5F …) gộp A:AP cắt ngang cả 2 bảng; số bản ghi 2 bên khác nhau nên có dòng chỉ một bên có dữ liệu; dòng trống vẫn có công thức 金額 (=0, hiện trống); tiểu kế 2 bên, ô 合計, dải 御見積金額 | 消費税 | 税込金額 ở trên lấy lại ô 合計. |
| `C6_厨房機器リース_御見積書.xlsx` | Semi-structured | 4 | D3, D4, D5 | JSON (báo giá) + ignore (giá vốn ngoài vùng in) | 1 | 254 | 105 | 5 | Báo giá thiết bị bếp trên 方眼紙: bảng phí tháng có nhãn gộp dọc A:G bao cả header, các dòng và dòng tổng; dải 御見積金額 | 消費税 | 税込金額 cho phí ban đầu; bảng 機器 (A:W, 5 cột) và 工事 (Y:AP) dùng chung dòng, bản ghi cao 2 dòng, dòng tên nhóm cắt ngang; NGOÀI vùng in (AR:BN) có thêm 2 bảng giá vốn nội bộ cùng dòng, lấy 数量 từ bảng trong vùng in, và ô 粗利. PDF không có phần này. |
| `C7_展示会ブース施工_御見積書.xlsx` | Semi-structured | 4 | D3, D4, D5 | JSON | 1 | 189 | 36 | 5 | Báo giá thi công gian hàng triển lãm trên 方眼紙: bảng 費用総括 ở trên lấy tiểu kế của 4 bảng bên dưới; 4 bảng xếp chồng, MỖI BẢNG CHIA CỘT KHÁC NHAU (ranh giới cột không thẳng hàng giữa các bảng); bảng 2 có header 2 tầng (本体 / 設置 gộp ngang trên 単価・数量・金額); bảng 3 có cột 工程 gộp dọc không đều (3 / 1 / 2 dòng); thanh tiêu đề và ghi chú gộp A:AP chen giữa các bảng; 出精値引 âm. |
| `D3_農産物出荷実績_ピボット.xlsx` | Mixed | 3 | D3, D4, D5 | DB (明細) + ignore (集計, pivot: số dẫn xuất) | 3 | 164 | 26 | 3 | Kết quả xuất hàng nông sản: sheet 「出荷明細」 là bảng dữ liệu gốc; sheet 「月別集計」 dùng SUMIFS theo tháng × mặt hàng với dòng tổng tháng SUBTOTAL, các dòng chi tiết được nhóm (outline) và tháng 4, 5 đang thu gọn; sheet 「ピボット」 có pivot table thật (tạo bằng LibreOffice UNO) mặt hàng × tháng, tổng số lượng; 1 dòng văn bản ghi chú. |
| `D4_外来予約枠ルール.xlsx` | Mixed | 4 | D3 | DB (khung, số đặt) + Rules (quy tắc) | 2 | 75 | 0 | 2 | Bảng khung đặt lịch khám ngoại trú: header 3 cấp (曜日 → 午前/午後 → 枠/予約), 診療科 và 備考 gộp dọc 3 dòng; định dạng có điều kiện mang nghĩa (nền hồng = đã kín chỗ, ngừng nhận; nền xám = nghỉ khám khi 枠 = 0) với chú giải bằng chữ; 1 threaded comment có trả lời (H9) cạnh 1 ghi chú kiểu cũ (A10); sheet 「運用ルール」 là quy tắc bằng chữ. |
| `D5_福祉用具レンタル_料金表と規約.xlsx` | Mixed | 4 | D3, D4 | DB (料金表) + RAG (規約) + Rules (解約条件) | 1 | 114 | 30 | 2 | Bảng giá cho thuê dụng cụ hỗ trợ + quy định, trên 方眼紙: bảng giá header 2 tầng (利用者負担額 gộp ngang trên 1割 / 2割 / 3割), mỗi bản ghi cao 2 dòng, 品目 gộp dọc qua 1–3 bản ghi; điều khoản (第1条…) là khối chữ gộp nhiều dòng; bảng điều kiện huỷ có 区分 gộp dọc; điều kiện thuê (要介護2以上) nằm trong cột 備考 của bảng giá. |

## Khó khăn cho công cụ trích xuất, theo file (đã chạy thử openpyxl 3.1.5, pandas 3.1.1 với engine openpyxl và calamine, python-calamine 0.9.1)

### A3_農薬散布作業基準.xlsx (Knowledge/Text, mức 3, D3)

Tính năng: chữ dọc 縦書き, ô gộp không đều / lồng nhau, màu nền mang nghĩa + chú giải trong sheet, gạch ngang = dòng đã huỷ, ghi chú (legacy note)

- python-calamine trả 21 vùng gộp (merged_cell_ranges) nhưng giá trị chỉ ở ô trái-trên; pandas không có thông tin gộp: A6–A9, A11–A14, A16–A17 (区分) trống → phải fill-down theo vùng gộp.
- Chữ dọc 縦書き: openpyxl alignment.textRotation = 255; giá trị chữ giống nhau ở mọi công cụ (chỉ là hiển thị).
- Màu nền vàng / xám chỉ openpyxl thấy (fill.fgColor.rgb = 'FFFFFF00' / 'FFD9D9D9'). Gạch ngang dòng 11 chỉ openpyxl thấy (font.strike = True): pandas / calamine đọc 「散布は早朝5時以前に行う。」 như quy định hiện hành, mâu thuẫn với dòng 12 cùng mục 時間帯.
- Ghi chú C10 (tiêu chuẩn cũ 5m/s) chỉ openpyxl đọc được (author 担当者).

### A4_ホテル客室清掃マニュアル.xlsx (Knowledge/Text, mức 4, D3)

Tính năng: shape hình chữ nhật có chữ, mũi tên connector, mũi tên khối, nhóm shape, nhóm dòng (outline) thu gọn, giá trị trong ô gộp không ở ô trái-trên, ảnh trôi, ảnh gắn theo ô, ảnh trong ô (Place in cell), nội dung chỉ có trong shape / ảnh

- Luồng công việc chỉ nằm trong shape (4 hình chữ nhật, 3 connector mũi tên, 1 mũi tên khối, 1 nhóm 2 shape): openpyxl, pandas, python-calamine đều không đọc shape. openpyxl load rồi save xoá toàn bộ shape và nhóm (đã thử). Chỉ đọc được từ XML drawing hoặc ảnh render.
- Ô bị che E12 (tiêu chuẩn cũ): openpyxl chế độ thường trả None (MergedCell), nhưng openpyxl read_only, pandas (cả 2 engine) và python-calamine đều trả 「連泊時は3日ごとに交換（旧基準）」 như một ô bình thường cạnh D12 → lẫn tiêu chuẩn cũ với mới. LibreOffice cũng hiện và xuất giá trị này.
- Ảnh trong ô G12 (Place in cell): openpyxl trả '#VALUE!', python-calamine trả '', pandas trả NaN; ảnh không có trong ws._images; LibreOffice 26.2 hiện '#VALUE!'. openpyxl save xoá phần richData (mất ảnh).
- Ảnh logo (trôi) và ảnh bố trí khăn (gắn theo ô): openpyxl ws._images thấy cả 2, đều là TwoCellAnchor, phân biệt bằng editAs = 'absolute' / None; pandas / calamine không thấy ảnh. Bố trí khăn chỉ có trong ảnh → cần OCR / VLM.
- Dòng con 10–11, 13–15, 17–18 đang thu gọn: openpyxl thấy hidden + outlineLevel = 1; pandas / calamine trả như dòng thường (chỉ cột C có chữ) → phải gắn vào bước cha ở dòng trên (tổng ở trên, outline summary above).

### B3_部品寸法検査記録.xlsx (Structured, mức 3, D3, D4)

Tính năng: header 3 cấp, màu nền mang nghĩa + chú giải trong sheet, freeze panes, AVERAGE, số thập phân 0.000 / 0.00, ô gộp dọc trong header

- Header 3 cấp dòng 4–6: '寸法検査' chỉ ở C4, '外径 …' chỉ ở C5 (D4:H4, D5:E5 trống ở pandas / calamine); calamine trả 10 vùng gộp. Phải fill ngang theo vùng gộp rồi ghép 3 dòng.
- Màu nền chỉ openpyxl thấy (fill.fgColor.rgb 'FFFFFF00' / 'FFFFC7CE'). Ô vàng C9, G13, F15 (cần đo lại) không suy ra được từ số; ô hồng E12, H10 trùng với giá trị ngoài dung sai.
- Freeze C7: chỉ openpyxl (ws.freeze_panes = 'C7').
- AVERAGE: cả 4 cách đọc trả giá trị đã lưu (float); định dạng 0.000 / 0.00 chỉ có ở openpyxl (number_format).

### B4_生徒名簿_部活動.xlsx (Structured, mức 4, D3, D5)

Tính năng: 2 bảng sát nhau không có cột trống, furigana (phonetic), gạch ngang = dòng đã huỷ, số điện thoại dạng chữ, tiêu đề gộp trên cả hai bảng

- Furigana: openpyxl, pandas (2 engine) và python-calamine đều chỉ trả chữ gốc (「青木 葵」), mất cách đọc; cách đọc chỉ có trong <rPh> của sharedStrings.xml. openpyxl load / save xoá furigana (đã thử).
- Hai bảng sát nhau (A:E và F:H, không có cột trống): mọi công cụ trả 1 lưới 8 cột; dòng 4–9 chứa cả học sinh lẫn câu lạc bộ, dòng 10–15 cột F:H trống.
- Gạch ngang dòng 7, 12 (chuyển trường) chỉ openpyxl thấy (font.strike = True): công cụ khác đếm 12 học sinh thay vì 10.
- Số điện thoại lưu dạng chữ: giữ nguyên ở mọi công cụ.

### B5_ビル清掃_年間作業計画表.xlsx (Structured, mức 3, D3, D4)

Tính năng: header 2 tầng, ô gộp dọc lồng nhau (大分類 ⊃ 中分類), số dòng gộp không đều, ký hiệu ○ / ◎ có chú giải, 2 bảng xếp chồng dùng chung cột, COUNTA / SUM

- 大分類 (A6:A9, A10:A15) và 中分類 (B6:B7, B8:B9, B10:B12, B13:B14) gộp dọc lồng nhau: pandas / calamine chỉ có chữ ở dòng đầu, các dòng dưới trống → fill-down 2 cấp; nhóm 衛生管理 / 害虫 chỉ 1 dòng nên không gộp.
- Header 2 tầng: '上期' chỉ ở E4, '下期' chỉ ở K4, tháng ở dòng 5; pandas header=0 lấy dòng tiêu đề A1.
- 2 bảng xếp chồng (T1 A4:Q16, T2 A19:Q23) trên cùng lưới cột: mọi công cụ trả 1 lưới 17 cột; fill-down ngây thơ cột A qua dòng trống 17–18 sẽ gán nhầm 大分類 cho tiêu đề bảng 2.
- ○ / ◎ là chữ, giữ nguyên ở mọi công cụ; nghĩa của ◎ (立会い) chỉ có trong chú giải A2.

### C3_動物病院_診療明細書.xlsx (Semi-structured, mức 3, D3, D4)

Tính năng: giá trị trong ô gộp không ở ô trái-trên, ô gộp lồng / không đều, chữ đỏ = cần chú ý, khối đầu gộp ô, công thức tổng / thuế

- Ô bị che F20 chứa tổng cũ 31,570: openpyxl chế độ thường trả None, nhưng openpyxl read_only, pandas (2 engine) và python-calamine trả 31570 ngay cạnh tổng thật E20 (¥34,606) → dòng 合計 có 2 số. LibreOffice cũng hiển thị ¥31,570 ở F20 (Excel không).
- Chữ đỏ dòng 24–25 chỉ openpyxl thấy (font.color.rgb = 'FFFF0000').
- 区分 gộp dọc (A8:A9, A10:A12, …): pandas trống ở các dòng dưới → fill-down; calamine trả 30 vùng gộp (kể cả E:F mỗi dòng).

### C4_設備定期点検見積書.xlsx (Semi-structured, mức 4, D3, D4, D5)

Tính năng: 2 bảng sát nhau không có cột trống, chữ dọc 縦書き, ô gộp không đều, print titles, ngắt trang thủ công, header / footer trang in, vùng in, tham chiếu ngược lên ô tóm tắt

- Hai bảng B:F (作業費) và G:J (部品費) sát nhau trên dòng 8–20: mọi công cụ đọc theo dòng trộn hạng mục 作業 và 部品 vào cùng một dòng, không có cột trống để tách; chỉ header gộp B8:F8 / G8:J8 cho biết ranh giới.
- Nhãn chữ dọc A8:A20 (textRotation = 255 ở openpyxl): pandas đặt chữ ở A8, các dòng dưới trống. B13:B14 gộp: dòng 14 không có tên hạng mục ở pandas / calamine.
- Print titles '$8:$9', ngắt trang sau dòng 20, header phải 「見積番号 MT-2025-0412」, footer '&P / &N': chỉ openpyxl.
- E6 (御見積金額) = F20 + J20: cùng số tiền xuất hiện ở tóm tắt và ở 2 dòng tổng; không được cộng đôi.

### C5_オフィス移転_御見積書.xlsx (Semi-structured, mức 4, D3, D4, D5)

Tính năng: 方眼紙 (cột rộng 2.3), ≈200 vùng gộp, 2 bảng cạnh nhau dùng chung dòng, bản ghi cao 2 dòng, dòng tên nhóm cắt ngang 2 bảng, dòng trống có công thức (0 hiện trống), nhãn : giá trị trong khối gộp, dải tổng ngang (key-value), tham chiếu ngược lên ô tóm tắt, vùng in

- 196 vùng gộp: python-calamine trả đủ 196 (merged_cell_ranges), giá trị chỉ ở ô trái-trên; openpyxl chế độ thường trả None cho ô bị che; pandas không có thông tin gộp.
- 2 bảng dùng chung dòng: pandas / calamine trả 1 lưới 40 cột, mỗi dòng chứa cả hạng mục 什器 lẫn 作業 (vd dòng 21: 'デスク…' | 336000 | '旧什器 搬出・梱包' | 98000). Cột ranh giới X không có giá trị, nhưng 20 cột khác (B, D, E, I…) cũng không có giá trị vì bị che bởi vùng gộp → tách theo 'cột trống' không được.
- Bản ghi cao 2 dòng: dòng thứ 2 của mỗi bản ghi trống ở mọi công cụ → đếm theo dòng sẽ ra gấp đôi bản ghi, một nửa trống.
- Dòng tên nhóm (A：本社 5F 執務室 …) chỉ có chữ ở cột A, dùng chung cho cả 2 bảng.
- 19 ô 金額 của dòng trống lưu 0 (định dạng '#,##0;-#,##0;""' nên Excel hiện trống): pandas / calamine / openpyxl data_only trả 0 → thành bản ghi ma (dòng 29: 0 | 0).
- pandas (cả 2 engine): cột AI có ngày 作成日 (AI4) nên cả cột thành datetime64, 70 ô trống thành NaT.
- Vùng in A1:AP72 chỉ openpyxl thấy (ws.print_area); calamine / pandas cắt còn 40 cột (AO:AP chỉ có ô bị che).

### C6_厨房機器リース_御見積書.xlsx (Semi-structured, mức 4, D3, D4, D5)

Tính năng: 方眼紙 (cột rộng 2.3), ≈290 vùng gộp, 4 bảng dùng chung dòng (2 trong, 2 ngoài vùng in), nhãn gộp dọc bao cả bảng, bản ghi cao 2 dòng, dòng tên nhóm cắt ngang, vùng ngoài vùng in, dòng trống có công thức (0 hiện trống), dải tổng ngang (key-value), 2 kỳ tính tiền (月額 / 初期), tham chiếu chéo giữa bảng cùng dòng

- 306 vùng gộp; calamine trả đủ, giá trị chỉ ở ô trái-trên; bản ghi cao 2 dòng (dòng thứ 2 trống ở mọi công cụ).
- Bảng giá vốn ngoài vùng in (AR:BN) được pandas / calamine / openpyxl đọc như cột thường, cùng dòng với hạng mục báo giá (vd dòng 31: … | 980000 | … | 690000 | 1 | 690000 | 52000 …) → số nội bộ lẫn vào báo giá; chỉ openpyxl print_area ('A1:AP73') cho biết ranh giới.
- Nhãn '月額\nリース料' chỉ ở A16 (vùng gộp A16:G21 bao cả header và dòng tổng): pandas / calamine trống ở A17:A21.
- 43 ô công thức lưu 0 nhưng Excel hiện trống (dòng 20 của bảng tháng, các dòng trống của 4 bảng): mọi công cụ trả 0.
- 4 bảng cùng dòng (機器 A:W, 工事 Y:AP, 機器原価 AR:BB, 工事原価 BD:BN): bảng giá vốn không có cột tên hàng, chỉ nối với hạng mục qua dòng; 数量 ở đó là công thức (=R31, =AK31).

### C7_展示会ブース施工_御見積書.xlsx (Semi-structured, mức 4, D3, D4, D5)

Tính năng: 方眼紙 (cột rộng 2.3), ≈200 vùng gộp, 5 bảng trong 1 sheet, lưới cột khác nhau giữa các bảng, header 2 tầng gộp ngang, ô gộp dọc không đều, ghi chú gộp chen giữa bảng, bảng tổng hợp tham chiếu xuống tiểu kế, số âm (値引), vùng in

- 5 bảng xếp chồng, mỗi bảng chia cột khác nhau: cột 金額 là Q (費用総括), AA (造作), V / AF / AK (電気), AB (人件費), W (運搬) → pandas header theo 1 dòng cho cả sheet vô nghĩa; mọi công cụ trả 1 lưới 37 cột.
- Header 2 tầng của bảng 電気・照明: dòng dưới có 2 lần '単価' và 2 lần '金額'; '本体' / '設置' chỉ ở ô đầu của vùng gộp → phải ghép tên cột theo vùng gộp.
- 工程 gộp dọc 3 / 1 / 2 dòng: pandas / calamine chỉ có chữ ở dòng đầu → fill-down theo vùng gộp (không theo ô trống, vì cột 備考 cũng có ô trống thật).
- 費用総括 ở trên tham chiếu xuống ô 小計 của 4 bảng: mọi công cụ trả giá trị đã lưu; cùng số tiền xuất hiện 2 lần (dòng tổng của bảng và dòng 総括), không được cộng đôi.
- pandas (cả 2 engine): cột AI có ngày 作成日 nên thành datetime64, 65 ô trống thành NaT.

### D3_農産物出荷実績_ピボット.xlsx (Mixed, mức 3, D3, D4, D5)

Tính năng: pivot table, nhóm dòng (outline) thu gọn, SUBTOTAL, SUMIFS khác sheet, ghi chú văn bản

- Pivot (do LibreOffice tạo): openpyxl đọc định nghĩa (ws._pivots: tên, location A3:E8) và giữ pivot khi save; giá trị pivot là ô thường đã lưu → pandas / calamine đọc như một bảng, không biết là số dẫn xuất.
- Caption 'Sum - 数量(kg)' là của LibreOffice. LibreOffice mở lại file sẽ dựng lại pivot và đổi '総計' thành 'Total Result' (bỏ qua grandTotalCaption); Excel hiển thị giá trị đã lưu.
- Outline: openpyxl thấy dòng ẩn [2, 3, 4, 6, 7, 8] (tháng 4, 5 thu gọn); pandas / calamine trả đủ dòng chi tiết + dòng tổng tháng + 総計 → cộng cả cột 数量 sẽ ra gấp 3 lần.
- File được LibreOffice lưu lại (để thêm pivot); cả 4 cách đọc vẫn trả đúng giá trị đã lưu của SUMIFS / SUBTOTAL.

### D4_外来予約枠ルール.xlsx (Mixed, mức 4, D3)

Tính năng: header 3 cấp, định dạng có điều kiện đổi nghĩa, threaded comment (có trả lời), legacy note, chú giải nghĩa định dạng bằng chữ, ô gộp dọc trong header

- Threaded comment H9: openpyxl chỉ thấy legacy note với đoạn mở đầu tiếng Anh '[Threaded comment] Your version of Excel…' và author 'tc={GUID}'; tên người viết / trả lời chỉ có trong xl/threadedComments và xl/persons. pandas / calamine không đọc comment. openpyxl save xoá threaded comment (đã thử).
- Định dạng có điều kiện (満枠 / 休診): openpyxl trả 2 quy tắc ('AND(B7>0,C7>=B7)' và công thức INDEX/MOD), không trả ô nào thoả; nghĩa chỉ có khi tự đánh giá quy tắc. Chú giải A2 là chữ.
- Header 3 cấp dòng 4–6: '月曜' chỉ ở B4, '午前' chỉ ở B5; pandas / calamine trống ở các ô còn lại của vùng gộp → fill ngang 2 cấp.
- Legacy note A10 đọc được bằng openpyxl (author 担当者).

### D5_福祉用具レンタル_料金表と規約.xlsx (Mixed, mức 4, D3, D4)

Tính năng: 方眼紙 (cột rộng 2.3), ≈110 vùng gộp, header 2 tầng, 品目 gộp dọc qua nhiều bản ghi, bản ghi cao 2 dòng, khối văn bản gộp nhiều dòng, bảng điều kiện có ô gộp dọc, quy tắc nằm trong cột 備考

- 品目 gộp dọc qua 2–6 dòng (車いす A8:F13 …), mỗi bản ghi cao 2 dòng: pandas / calamine có chữ 品目 ở dòng đầu, dòng thứ 2 của mỗi bản ghi trống hoàn toàn.
- Header 2 tầng: '利用者負担額（月額）' chỉ ở X6, '1割 / 2割 / 3割' ở dòng 7; các cột khác gộp dọc 2 dòng.
- Điều khoản: số điều (A:C) và nội dung (D:AP) gộp 3 dòng → mọi công cụ trả 1 dòng 2 ô + 2 dòng trống; nội dung là 1 chuỗi dài nằm ở cột D.
- '要介護2以上' (điều kiện thuê) nằm trong cột 備考 cỡ chữ 8: đọc được như chữ thường, công cụ không biết đó là quy tắc.
- 解約手数料 là chữ ('半月分', '無料', '請求停止'): giữ nguyên ở mọi công cụ.

## Cấu trúc file đáp án (.json)

Như `data/excel_fake/core/README.md`, thêm:

- `plan_days`; `format_meanings[]`: kiểu định dạng (fill / strike / font_color) → nghĩa, ô chú giải trong sheet (`legend_cell`, null = không có chú giải).
- `cells[]`: `style` + `style_meaning` (chỉ các ô mà định dạng mang nghĩa: `fill`, `strike`, `font_color`, `rotation`); ô bị che trong vùng gộp: `display` = '' (Excel không hiện), `stored_value`, `stored_display`, `covered_by_merge`; ảnh trong ô: `type` = `image_in_cell`, `stored_value` = '#VALUE!', `image_content`; furigana: `phonetic[]` (base, reading), `phonetic_text`; `hyperlink` (URL / mailto).
- `sheets[]`: `charts[]` (type, xml_element, title, series với categories / values), `pivots[]`, `outline_rows[]` / `outline_cols[]` (vùng, level, collapsed, dòng/cột tổng), `page_setup` (print_title_rows, header, footer, row_breaks_after), `panes` (freeze / split), `conditional_formats[]` (range, rule, style, meaning, `cells_matching` = ô mà điều kiện đúng), `images[].anchor_mode` (floating / move_and_size / move_no_size), `cell_images[]`, `shapes[]` (rect / roundRect / rightArrow / connector, chữ), `shape_groups[]`, `threaded_comments[]` (thread: author, time, text, reply; `legacy_note_text` = chữ mà công cụ cũ đọc được).
- `tables[]` có thể có `orientation` (bảng xoay) và `records`.
