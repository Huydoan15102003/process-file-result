# Bộ Excel giả D2: giá trị, kiểu dữ liệu và cấu trúc sheet cơ bản

Sinh bằng `bench/make_excel_fake_d2.py` (dùng lại bộ ghi của `bench/make_excel_fake.py`). **Dev**: do agent phát triển tạo. Đáp án mỗi file ở `<tên file>.json` cùng thư mục, ghi ra cùng lúc với file nên khớp chính xác; đã kiểm bằng LibreOffice tính lại toàn bộ công thức (`--check`). Mức độ khó, nơi đưa dữ liệu: giống `data/excel_fake/core/README.md`.

## Danh sách file

| File | Nhóm | Mức | Ngày KH | Nơi đưa | Sheet | Ô | Công thức | Bảng | Nội dung |
|---|---|---|---|---|---|---|---|---|---|
| `A1_動物病院ご案内.xlsx` | Knowledge/Text | 1 | D2 | RAG | 1 | 33 | 0 | 1 | Trang giới thiệu phòng khám thú y: 1 sheet, 1 bảng Mục – Nội dung từ A1; chữ có số toàn góc (９：００～１２：００), katakana nửa góc (ﾜｸﾁﾝ), ký tự đặc biệt ㈱ ㈲ ① 〒 ～ và 〜 (hai ký tự sóng khác nhau). |
| `A2_ホテル館内案内.xlsx` | Knowledge/Text | 2 | D2 | RAG (+ giờ mở cửa có thể vào DB) | 2 | 69 | 0 | 2 | Hướng dẫn khách sạn: sheet 館内施設 có giờ mở/đóng là giá trị thời gian (h:mm, hh:mm), một dòng giờ gõ dạng chữ, giờ qua nửa đêm (1:00 = hôm sau), chữ có khoảng trắng đầu/cuối; sheet お知らせ có ngày đăng lưu dạng CHỮ theo nhiều kiểu (2025/11/12, 令和7年11月12日, R7.11.12, 2025年11月12日) lẫn 1 ngày thật. |
| `A3_グループホーム運営規程.xlsx` | Knowledge/Text | 3 | D2 | RAG | 2 | 83 | 0 | 2 | Quy chế vận hành nhà dưỡng lão nhóm (giả): sheet 規程 bị khoá (protected), sheet 改定履歴 có header 2 tầng gộp ô, ngày quanh lúc đổi niên hiệu (平成31年4月30日 / 令和元年5月1日) ở 4 cách hiển thị (元年, 1年, R1.5.1, yyyy/mm/dd) và dạng chữ; workbook khoá cấu trúc. |
| `B1_太陽光発電量ログ.xlsx` | Structured | 1 | D2 | DB | 1 | 732 | 0 | 1 | Nhật ký phát điện hằng ngày của 50 nhà máy điện mặt trời (giả) × 1000 ngày: 1 sheet, bảng từ A1, 50,000 dòng × 12 cột, kiểu đơn giản. Dùng đo tốc độ / bộ nhớ của bộ đọc. File đáp án chỉ ghi ô mẫu + số dòng + tổng từng cột + checksum. |
| `B2_試薬マスタ.xlsx` | Structured | 2 | D2 | DB | 2 | 125 | 26 | 2 | Danh mục hoá chất phòng thí nghiệm (giả): bảng bắt đầu ở B4 (không phải A1), mã quản lý 16 chữ số dạng chữ và dạng số (số mất chữ số cuối), JAN 13 chữ số dạng số (1 dòng dạng chữ), nồng độ dạng khoa học, độ tinh khiết 0.00%, tên có katakana nửa góc và khoảng trắng đầu/cuối, tồn kho có ô trống thật và ô chuỗi rỗng, công thức trả "" và ISBLANK; sheet 調製記録 có 0.1+0.2 và 1/3. |
| `B3_ベーカリー月次損益.xlsx` | Structured | 3 | D2 | DB | 13 | 494 | 168 | 13 | Lãi lỗ hằng tháng của chuỗi tiệm bánh (giả): 12 sheet tháng 4月…3月 cùng một mẫu (tiêu đề gộp ô, dòng tính bằng công thức), số âm hiển thị (1,234) và ▲1,234; sheet 年間 cộng 12 sheet bằng tham chiếu 3D SUM('4月:3月'!C4). |
| `B4_清掃作業記録.xlsx` | Structured | 4 | D2 | DB | 2 | 326 | 48 | 2 | Nhật ký công việc vệ sinh toà nhà (giả): bảng bắt đầu ở B3, giờ bắt đầu/kết thúc là ngày-giờ, thời lượng [h]:mm tính bằng công thức (ca đêm qua nửa đêm), dòng trống giữa bảng, dòng header lặp lại giữa bảng (bản chép từ bản in), ô có định dạng kéo xuống tới dòng 10000 (used range lớn), cột ghi chú nội bộ ngoài vùng in; sheet 集計 tổng thời lượng > 24 giờ. |
| `C1_Translation_Invoice.xlsx` | Semi-structured | 1 | D2 | JSON | 1 | 48 | 9 | 1 | Hoá đơn dịch thuật bằng tiếng Anh (giả) gửi khách nước ngoài: tiền USD "$"#,##0.00, chiết khấu 3.50% hiển thị trong ngoặc ($70.49), thuế 0.00%, quy đổi sang EUR "€"#,##0.00; ngày yyyy-mm-dd. |
| `C2_リフォーム見積書.xlsx` | Semi-structured | 2 | D2 | JSON | 4 | 155 | 32 | 4 | Báo giá sửa nhà (giả): mỗi sheet một báo giá, tên sheet có khoảng trắng và ký hiệu (No.101 (田中様), No.102 鈴木様 #2, No.103 & 追加工事); ngày báo giá là CHỮ mỗi sheet một kiểu; địa chỉ số toàn góc, 〒, ㈱; giảm giá là số âm hiển thị ▲; sheet 一覧 lấy tổng từ từng sheet bằng tham chiếu có dấu nháy. |
| `C3_貸会議室利用明細.xlsx` | Semi-structured | 3 | D2 | JSON | 1 | 64 | 14 | 1 | Bảng kê thuê phòng họp (giả): sheet bị khoá; ngày-giờ phát hành; mỗi lượt có ngày, giờ bắt đầu/kết thúc (h:mm), thời lượng [h]:mm bằng công thức, tiền = ROUND(thời lượng×24×đơn giá); 1 dòng hoàn tiền huỷ (−) hiển thị (5,000); tổng giờ > 24 ([h]:mm); tiêu đề và ghi chú gộp ô; comment. |
| `D2_フィットネス勤務集計.xlsx` | Mixed | 2 | D2 | Rules (ルール) + DB (12 sheet tháng) | 14 | 628 | 132 | 14 | Tổng hợp giờ làm hằng tháng của câu lạc bộ thể hình (giả): sheet ルール (quy tắc dạng chữ), 12 sheet tháng 2025-04 … 2026-03 cùng mẫu (giờ ca hh:mm, tổng giờ [h]:mm, lương = ROUND(giờ×24×đơn giá)), sheet 年間 lấy dòng tổng của từng tháng. |
| `D3_車検整備見積.xlsx` | Mixed | 3 | D2 | Rules (料金ルール) + JSON (báo giá) | 4 | 129 | 29 | 4 | Bảng giá kiểm định – bảo dưỡng xe (giả): sheet 料金ルール có bảng giá header 2 tầng gộp ô + quy tắc dạng chữ ①②③; 3 sheet báo giá (mỗi sheet một báo giá, tên có khoảng trắng / ngoặc / ＆) lấy giá cơ bản từ sheet quy tắc; giảm giá số âm ▲ ở một báo giá, và gõ dạng CHỮ '▲3,000' ở báo giá khác (SUM bỏ qua). |
| `D4_マンション管理費按分.xlsx` | Mixed | 4 | D2 | Rules (説明, công thức) + DB (住戸) ; 原価 = ignore | 3 | 86 | 24 | 4 | Phân bổ phí quản lý chung cư (giả): sheet 按分計算 bị khoá, có 2 bảng nằm cạnh nhau trên cùng các dòng (費目 | 住戸), tỷ lệ sở hữu 0.00%, phí tháng = ROUND, chia 3 toà 10000/3 hiển thị 3,333 ×3 nhưng tổng 10,000; công thức trả ""; một số đơn giá lấy từ sheet 原価 ẩn kiểu very hidden; ghi chú nội bộ ngoài vùng in; sheet 説明 là quy tắc dạng chữ. |

## Khó khăn cho công cụ trích xuất, theo file

Ghi chú dưới đây là hành vi **đã chạy thử** với openpyxl 3.1.5 (`data_only=False` / `True`), pandas 3.1.1 (`engine='openpyxl'` và `engine='calamine'`) và python-calamine 0.9.1 trên đúng các file này.

### A1_動物病院ご案内.xlsx (Knowledge/Text, mức 1, D2)

Tính năng: 1 sheet, 1 bảng từ A1, số toàn góc trong chữ, katakana nửa góc, ký tự đặc biệt ㈱ ㈲ ① 〒, ～ (U+FF5E) và 〜 (U+301C)

- Cả 5 cách đọc (openpyxl data_only=False/True, pandas engine openpyxl/calamine, python-calamine) trả nguyên chữ: số toàn góc, ﾜｸﾁﾝ, ㈱ ㈲ ① 〒 không bị đổi.
- C2 dùng ～ (U+FF5E), C6 dùng 〜 (U+301C): đọc ra đúng mã gốc, nên tìm '～' sẽ không thấy C6.
- NFKC (unicodedata) đổi ～→'~' nhưng giữ 〜, đổi ㈱→'(株)', ①→'1', '９：００'→'9:00', ﾜｸﾁﾝ→'ワクチン': chỉ dùng NFKC cho khoá tìm kiếm, không ghi đè chữ gốc (① mất nghĩa thứ tự).
- Không có bẫy kiểu dữ liệu: file mức 1 làm mốc.

### A2_ホテル館内案内.xlsx (Knowledge/Text, mức 2, D2)

Tính năng: thời gian h:mm / hh:mm, giờ gõ dạng chữ, giờ qua nửa đêm, khoảng trắng đầu/cuối, ngày lưu dạng chữ nhiều kiểu, cột ngày lẫn kiểu (chữ + ngày thật), header không ở dòng 1, 2 sheet

- Giờ h:mm / hh:mm: openpyxl (2 chế độ), python-calamine, pandas (2 engine) đều trả datetime.time; pandas để cột dtype object.
- C8:D8 '7:00' / '23:00' và C9 '24時間' là CHỮ: mọi công cụ trả str, cùng cột với datetime.time → so sánh / sắp xếp giờ sai nếu không chuẩn hoá.
- D5 = time(1, 0) là 1 giờ sáng HÔM SAU: giá trị không mang thông tin 'hôm sau' (chỉ cột 備考 nói); tính D−C ra âm.
- Ô trống (D9, D11, C12): openpyxl None, python-calamine '', pandas NaN.
- Khoảng trắng đầu/cuối (' 2F レストラン', '最上階 ', '\u3000B1F') giữ nguyên ở mọi công cụ; không công cụ nào strip.
- お知らせ!A: 5 ô là CHỮ (2025/11/12, 令和7年11月5日, R7.10.28, 2025年10月20日, 2025/9/15) → mọi công cụ trả str; A8 là ngày thật: openpyxl/pandas trả datetime, python-calamine trả date. pandas KHÔNG tự đổi chữ ngày thành ngày (cột object lẫn str và datetime).
- pandas mặc định header=0 lấy dòng tiêu đề 1 làm header; phải chỉ header=3 (館内施設) / header=2 (お知らせ).

### A3_グループホーム運営規程.xlsx (Knowledge/Text, mức 3, D2)

Tính năng: sheet bị khoá (có mật khẩu), workbook khoá cấu trúc, ô gộp, header 2 tầng, ngày đổi niên hiệu, định dạng 元年 (x-gannen), 和暦 ggge / ge.m.d, ngày dạng chữ, comment, ①②

- Sheet 規程 bị khoá và workbook khoá cấu trúc: cả 3 công cụ vẫn đọc mọi ô, không cần mật khẩu (khoá chỉ chặn sửa). openpyxl thấy ws.protection.sheet=True và wb.security.lockStructure=True (mật khẩu lưu dạng hash 4 ký tự hex, vd 'BFA6'); pandas / python-calamine không báo khoá.
- Ngày ở [$-ja-JP-x-gannen]ggge, [$-411]ggge, [$-411]ge.m.d: openpyxl và pandas trả datetime, python-calamine trả date — đúng ngày, nhưng chữ hiển thị (令和元年5月1日 / 令和1年5月1日 / R1.5.1) mất; muốn trả lời theo 和暦 phải tự đổi niên hiệu (ranh giới 2019-05-01; 平成31年4月30日 là ngày cuối của 平成).
- LibreOffice 26.2 không hiểu [$-ja-JP-x-gannen]: hiện số seri (43585, 43586 …) thay cho 平成31年4月30日 / 令和元年5月1日 → công cụ chuyển qua LibreOffice (PDF / CSV) sẽ ra số. Định dạng [$-411]ggge thì LibreOffice hiện đúng 令和1年5月1日.
- Cột E 文書上の表記 là chữ ('令和元年5月1日', 'R2.1.6' …): mọi công cụ trả str.
- Cột 版 là CHỮ '1.0', '2.0': openpyxl / python-calamine trả str, nhưng pandas (cả 2 engine) đổi cả cột thành float64 (2.0, 1.1) → mất dạng chữ gốc.
- Header 2 tầng gộp ô: pandas header=[0,1] tạo MultiIndex có 'Unnamed: 2_level_1'; python-calamine merged_cell_ranges trả ((0,0),(0,1)) …; openpyxl merged_cells.ranges. Comment A5 chỉ openpyxl đọc được.

### B1_太陽光発電量ログ.xlsx (Structured, mức 1, D2)

Tính năng: 50,000 dòng × 12 cột, 1 bảng từ A1, ngày yyyy/mm/dd, số 0.0 / 0.00 / %, đáp án dạng mẫu + checksum

- 50.000 dòng × 12 cột, file 2,9 MB. Đo 1 lần trên máy dev (chỉ để so thứ tự, RSS tối đa của tiến trình): python-calamine to_python 0,32 s / ~69 MB; pandas engine=calamine 0,69 s / ~161 MB; openpyxl read_only=True + iter_rows 1,8 s / ~72 MB; openpyxl thường (data_only False hay True) 2,4–2,5 s / ~277 MB; pandas engine=openpyxl 3,4 s / ~123 MB.
- Mọi công cụ đọc đủ 50.000 dòng dữ liệu, không cắt bớt.
- python-calamine trả mọi số dạng float (No 1.0, 単価 32.0, 売電額 17129.0) và ngày dạng date; openpyxl trả int / float và datetime; pandas int64 / float64 và datetime64.
- Tổng 発電量 cộng float trong pandas ra 170183181.2, khớp column_sums ở lần chạy này; khi chấm nên cộng bằng Decimal từ giá trị ô.

### B2_試薬マスタ.xlsx (Structured, mức 2, D2)

Tính năng: bảng không bắt đầu ở A1, số 16 chữ số mất độ chính xác, JAN 13 chữ số: số và chữ, dạng khoa học 0.00E+00, % có 2 số lẻ, katakana nửa góc, khoảng trắng đầu/cuối, chuỗi rỗng vs ô trống, công thức trả "", ISBLANK, 0.1+0.2, 1/3 hiển thị làm tròn, so sánh số thực trong công thức

- Bảng bắt đầu ở B4: python-calamine to_python() bỏ cột A trống (sheet.start = (0, 1)) nên chỉ số cột lệch 1 so với địa chỉ Excel; openpyxl và pandas (2 engine) giữ cột A (pandas: cột 'Unnamed: 0' toàn NaN). pandas mặc định lấy dòng 1 (tiêu đề) làm header; cần header=3.
- 管理ID là CHỮ 16 chữ số: openpyxl / python-calamine trả str, nhưng pandas (2 engine) tự đổi cả cột chữ toàn chữ số thành int64. Ở đây int64 còn đủ 16 chữ số, nhưng mã có số 0 đầu sẽ mất; dtype=str giữ được chữ.
- 管理ID(数値) là số đã mất chữ số cuối (2025110100000010 thay vì …017, như khi gõ 16 chữ số vào Excel): mọi công cụ trả đúng số đã lưu, không công cụ nào biết số gốc; python-calamine trả float 2025110100000010.0.
- JANコード số định dạng '0': openpyxl / pandas int, python-calamine float (4512345000011.0). D10 là CHỮ '4512345000066': openpyxl / calamine trả str, pandas đổi thành int (cả cột int64) nên không còn biết ô này là chữ.
- 濃度 0.00E+00 và 純度 0.00%: mọi công cụ trả số thô (0.001, 6e-06, 0.9999); chữ '1.00E-03', '99.99%' mất. pandas dtype=str cho '6e-06' (repr Python), không phải '6.00E-06'.
- 品名 katakana nửa góc và khoảng trắng đầu/cuối (' 塩化ナトリウム', 'グルコース\u3000') giữ nguyên ở mọi công cụ.
- I7 là chuỗi rỗng, I8 là ô trống: openpyxl trả '' và None (phân biệt được); python-calamine trả '' cho cả hai; pandas NaN cho cả hai.
- K7 =ISBLANK(I7) lưu FALSE, K8 lưu TRUE: mọi công cụ đọc giá trị lưu nên đúng; nhưng LibreOffice khi tính lại cho K7 = TRUE (mất chuỗi rỗng lúc mở) — khác Excel.
- J7 / J8 công thức trả "": openpyxl data_only=True trả None (giống ô trống, không phải ''), python-calamine '', pandas NaN.
- 調製記録: D2 =0.1+0.2 → mọi công cụ trả 0.30000000000000004 (Excel hiện 0.3), D4 3.3000000000000003, D5 0.7999999999999999; F (=D=E) lưu TRUE vì Excel so 15 chữ số, còn so float trong Python ra False. G =D/3 trả 0.10000000000000002 (Excel hiện 0.100).

### B3_ベーカリー月次損益.xlsx (Structured, mức 3, D2)

Tính năng: 12 sheet cùng mẫu, số âm (1,000), số âm ▲1,000, tham chiếu 3D giữa sheet, ô gộp tiêu đề, tên sheet bắt đầu bằng số

- 12 sheet tháng + 年間: pandas sheet_name=None trả 13 DataFrame cùng cột; openpyxl / python-calamine liệt kê đủ 13 sheet. Không công cụ nào báo các sheet cùng mẫu; phải tự nhận (header giống nhau) để gộp, và không cộng thêm 年間.
- Số âm (1,234) và ▲1,234 chỉ là định dạng: mọi công cụ trả số âm thô (-47880, -252960; python-calamine -47880.0). Qua LibreOffice (CSV như hiển thị) thì ra chữ '(47,880)' / '▲252,960', phải đổi ngược.
- 年間 dùng tham chiếu 3D =SUM('4月:3月'!C4): openpyxl data_only=False trả nguyên chuỗi công thức; giá trị lưu đọc được bằng data_only=True / python-calamine / pandas.
- Tiêu đề gộp A1:D1: python-calamine merged_cell_ranges [((0,0),(0,3))]; pandas cần header=2.

### B4_清掃作業記録.xlsx (Structured, mức 4, D2)

Tính năng: bảng không bắt đầu ở A1, ngày-giờ yyyy/mm/dd hh:mm, thời lượng [h]:mm, dòng trống giữa bảng, header lặp giữa bảng, used range tới dòng 10000, ngoài vùng in, COUNTIF / SUMIF, tổng giờ > 24

- Ô có viền kéo tới dòng 10000: openpyxl max_row = 10000, dimensions 'A1:I10000' (cả read_only), iter_rows trả 10000 dòng (phần lớn None); python-calamine bỏ ô chỉ có định dạng (end = (45, 8), 46 dòng); pandas (2 engine) bỏ dòng trống cuối (43 dòng với header=2).
- 開始 / 終了 ngày-giờ: openpyxl, pandas, python-calamine đều trả datetime đủ giờ phút.
- 作業時間 [h]:mm: openpyxl data_only=True, python-calamine và pandas trả datetime.timedelta; tổng 集計!C5 = timedelta(days=5, seconds=75600) tức 141:00 — pandas in '5 days 21:00:00', không phải '141:00'.
- Dòng trống 14, 36 và dòng header lặp 25: pandas giữ là dòng NaN và dòng chữ '作業ID', '開始日時' …; vì có dòng chữ lẫn vào nên cột 開始日時 / 作業時間 thành dtype object (không phải datetime64). Phải bỏ 2 loại dòng này trước khi vào DB.
- Cột I (ghi chú nội bộ) nằm ngoài vùng in A1:H46: chỉ openpyxl đọc được vùng in (ws.print_area); pandas đặt cột I là 'Unnamed: 8'.

### C1_Translation_Invoice.xlsx (Semi-structured, mức 1, D2)

Tính năng: tiếng Anh, USD $#,##0.00, EUR €#,##0.00, âm trong ngoặc ($...), % 2 số lẻ, ngày yyyy-mm-dd, số lẻ (0.12 × 12345)

- Tiền "$"#,##0.00, ("$"…) và "€"#,##0.00: mọi công cụ trả số thô (1481.4, -70.49, 1797.65); ký hiệu tiền tệ chỉ có trong number_format (chỉ openpyxl đọc được) → chỉ đọc giá trị thì không biết ô nào USD, ô nào EUR.
- Giảm giá −70.49 hiển thị ($70.49): chỉ khi đọc chữ hiển thị mới gặp ngoặc.
- Ngày yyyy-mm-dd: openpyxl / pandas datetime, python-calamine date. 3.50% trả 0.035; Qty 6.5 trả 6.5.

### C2_リフォーム見積書.xlsx (Semi-structured, mức 2, D2)

Tính năng: 1 báo giá / 1 sheet, tên sheet có khoảng trắng / ký hiệu, ngày lưu dạng chữ, số toàn góc trong chữ, 〒 ㈱, ▲ số âm, tham chiếu sheet có dấu nháy, header không ở dòng 1

- Tên sheet có khoảng trắng / ngoặc / # / &: cả 3 công cụ trả đúng tên ('No.102 鈴木様 #2', 'No.103 & 追加工事'); công thức trên 一覧 có dấu nháy (='No.102 鈴木様 #2'!F5), openpyxl data_only=False trả nguyên chuỗi này.
- Ngày báo giá là CHỮ ('令和7年11月12日', 'R7.11.14', '2025年11月20日'): mọi công cụ trả str; cần đổi sang ngày (khoá means trong JSON).
- Số toàn góc ('〒９９０－０８１２', 'Ｗ２５５０') và ㈱ giữ nguyên ở mọi công cụ.
- Giảm giá −20000 hiển thị ▲20,000: mọi công cụ trả -20000 (python-calamine -20000.0).
- Công thức 一覧!B/C/D trả chữ từ sheet khác: data_only=True / python-calamine / pandas trả chuỗi đã lưu ('No.102', 'R7.11.14').

### C3_貸会議室利用明細.xlsx (Semi-structured, mức 3, D2)

Tính năng: sheet bị khoá, ngày-giờ, thời gian h:mm, thời lượng [h]:mm, giờ × 24 × đơn giá, số âm (5,000), ô gộp, comment, tổng giờ > 24

- Sheet bị khoá: đọc bình thường ở mọi công cụ; chỉ openpyxl thấy ws.protection.sheet=True.
- 発行日時: datetime(2025, 11, 12, 17, 45) ở cả 3 công cụ. 開始 / 終了 (h:mm): datetime.time.
- 利用時間 (=D−C, [h]:mm): datetime.timedelta (3:30:00); 合計利用時間 E14 = timedelta(days=1, seconds=27000), Excel hiện '31:30'.
- 金額 =ROUND(E×24×F): thời lượng là phân số của ngày nên phải ×24 mới ra giờ — bộ đọc trả timedelta thì phải đổi đơn vị trước khi kiểm phép nhân. openpyxl / calamine đọc 15400.0 (float), pandas 15400 (int64).
- Hoàn tiền −5000 hiển thị (5,000): mọi công cụ trả -5000.
- openpyxl dimensions 'A1:G19' (vùng gộp ghi chú A18:G19) nhưng python-calamine end (17, 6): calamine không tính phần trống của ô gộp. Comment G12 chỉ openpyxl đọc được.

### D2_フィットネス勤務集計.xlsx (Mixed, mức 2, D2)

Tính năng: 12 sheet cùng mẫu, thời gian hh:mm, thời lượng [h]:mm, giờ × 24 × đơn giá, quy tắc dạng chữ, tham chiếu sang sheet tên có dấu -, header không ở dòng 1

- 14 sheet (ルール, 12 tháng, 年間): pandas sheet_name=None trả 14 DataFrame; không công cụ nào báo 12 sheet cùng mẫu.
- 基本開始 / 基本終了 hh:mm: datetime.time ở mọi công cụ; pandas cột object, in '06:00:00'.
- 総勤務時間 [h]:mm (giá trị nhập): openpyxl / python-calamine trả timedelta(days=3, seconds=48600) = 85:30; pandas dtype timedelta64, in '3 days 13:30:00'. Không công cụ nào trả '85:30' như Excel hiện.
- 時給 trong pandas thành float64 (1200.0) vì dòng 合計 để trống ô 時給 (NaN).
- 年間!A '2025-04' là chữ; pandas giữ là chữ (không đổi thành ngày).

### D3_車検整備見積.xlsx (Mixed, mức 3, D2)

Tính năng: 1 báo giá / 1 sheet, tên sheet có ký hiệu, ▲ số âm, ▲ gõ dạng chữ (SUM bỏ qua), header 2 tầng gộp ô, công thức khác sheet, quy tắc dạng chữ ①②③

- 見積② D12 là CHỮ '▲3,000': mọi công cụ trả str '▲3,000'; 小計 =SUM(D7:D12) lưu 37400 (không trừ 3000) → đúng theo công thức nhưng sai theo quy tắc ②. Phép kiểm 'cộng dòng = tiểu kế' chỉ bắt được nếu đổi ô chữ ▲ thành số âm rồi so.
- 見積① C11 / D11 là số −3000 định dạng ▲: mọi công cụ trả -3000.
- 単価 lấy từ sheet khác (=料金ルール!B6): giá trị lưu 19000 đọc được ở mọi công cụ; nguồn chỉ thấy với openpyxl data_only=False.
- Tên sheet '見積① 軽 (R7-11)', '見積② 小型＆代車' (＆ toàn góc), '見積③-保留(再見積)': đọc đúng ở mọi công cụ.
- Header 2 tầng ở 料金ルール (gộp A3:A4, B3:C3, D3:E3): pandas cần header=[2,3].

### D4_マンション管理費按分.xlsx (Mixed, mức 4, D2)

Tính năng: sheet very hidden, sheet bị khoá, 2 bảng cạnh nhau, % 2 số lẻ, 1/3 hiển thị làm tròn, tổng hiển thị ≠ cộng các số hiển thị, công thức trả "", công thức lấy từ sheet very hidden, ngoài vùng in, quy tắc dạng chữ

- Sheet 原価 very hidden: pandas sheet_name=None vẫn trả cả 3 sheet ('按分計算', '説明', '原価') mà không báo ẩn; python-calamine sheets_metadata ghi VeryHidden; openpyxl sheet_state 'veryHidden'. Bộ đọc không lọc sẽ đưa giá vốn nội bộ ra ngoài.
- B5 =原価!B3*12 và B19 =原価!B2: giá trị lưu đọc được ở mọi công cụ; nguồn (sheet very hidden) chỉ thấy khi đọc công thức (openpyxl data_only=False).
- 2 bảng cạnh nhau trên cùng dòng (A3:C8 và E3:I9, cột D trống): pandas header=2 gộp thành 1 DataFrame 11 cột ('Unnamed: 3' ở giữa) và còn lấy ghi chú K3 làm tên cột; phải tách bảng theo cột trống.
- 持分割合 0.00%: số thô (0.1890909090909091). B14:B16 =10000/3 trả 3333.3333333333335 (Excel hiện 3,333), B17 = 10000.
- I4 công thức trả "": openpyxl data_only=True None, python-calamine '', pandas NaN.
- 住戸 '101' … là chữ: pandas giữ str ở đây chỉ vì cột có chữ '合計' (so với B2: cột chữ toàn chữ số bị đổi thành số).
- Ngoài vùng in (K3): chỉ openpyxl biết vùng in '按分計算'!$A$1:$I$19. Sheet bị khoá: đọc bình thường.

## Khác với file đáp án của bộ chính

- `plan_days`: ngày trong kế hoạch mà file phục vụ.
- `cells[].type` thêm `time`, `datetime`, `duration` (số thập phân của ngày, định dạng giờ / ngày-giờ / `[h]:mm`; `value` là `HH:MM:SS`, ISO, hoặc `H:MM:SS` có thể > 24 giờ; `serial` là số Excel lưu) và `empty` (ô trống được ghi rõ để phân biệt với chuỗi rỗng: chuỗi rỗng là `type: text, value: ""`).
- `cells[].means`: nghĩa của ô khi ô là chữ trông như ngày / giờ (ví dụ `"R7.11.12"` → `2025-11-12`) hoặc là số đã mất độ chính xác.
- `sheets[].state` có thể là `veryHidden`; `sheets[].protection` (khoá sheet + mật khẩu do bộ sinh đặt); `sheets[].used_range` (vùng openpyxl báo, khi khác xa vùng dữ liệu); `workbook_protection` (khoá cấu trúc workbook).
- `large_table_check` (chỉ file lớn): `cells[]` chỉ chứa các dòng mẫu; thêm số dòng, tổng từng cột số (Decimal), đếm theo 状態 và SHA-256 của chữ hiển thị. Cách chấm ghi trong `how_to_grade`.

## Kiểm (`--check`)

- Mọi file trừ file lớn: dùng nguyên `check()` của bộ chính (LibreOffice tính lại, so chữ hiển thị từng ô; ô gộp, trạng thái sheet, validation, comment, dòng ẩn, text box, ảnh, tên). Thêm: tên/thứ tự sheet, khoá sheet, khoá cấu trúc workbook, used range, cột ẩn, vùng in, ô trống thật vs chuỗi rỗng, định dạng các ô giờ.
- Khác biệt LibreOffice được chấp nhận (một loại duy nhất): ô định dạng `[$-ja-JP-x-gannen]ggge"年"m"月"d"日"` (A3 改定履歴 cột A). LibreOffice 26.2 không biết locale này và hiện số seri; Excel ja-JP hiện 令和元年5月1日. Chỉ chấp nhận khi LibreOffice hiện đúng số seri của ô đó; ngoài ra vẫn báo lỗi. Cột F cùng dòng (định dạng `[$-411]ggge`) được kiểm bình thường (令和1年…).
- File lớn (B1): LibreOffice xuất toàn bộ 50.001 dòng ra CSV; so từng ô của các dòng mẫu, tính lại SHA-256 chữ hiển thị của cả bảng và so với `sha256_display`, và kiểm không có ô nào ngoài A1:L50001.
