# Độ phủ của bộ test theo kế hoạch (D1–D10)

Sinh bằng `bench/make_excel_fake_coverage.py` từ các `index.json`. Mọi file trong `data/excel_fake/` là **dev** (agent phát triển tạo); số đo cuối dùng bộ holdout `data/holdout_excel/` (agent mù tạo, đáp án ở `data/_answer_key/excel_holdout/`, nhóm phát triển không mở).

## Tổng quan

| Bộ | Thư mục | Số file | Dùng cho |
|---|---|---|---|
| core | `data/excel_fake/core` | 16 | D2, D3, D4, D5 |
| d2_basic | `data/excel_fake/d2_basic` | 13 | D2 |
| d3_complex | `data/excel_fake/d3_complex` | 13 | D3, D4, D5 |
| d4_formula | `data/excel_fake/d4_formula` | 14 | D4, D5 |
| formats | `data/excel_fake/formats` | 11 | D2, D3 |
| d2_traps | `data/excel_fake/d2_traps` | 10 | D2 |
| pdf | `data/excel_fake/pdf` | 56 PDF + 168 scan + 15 D9 | D6, D7, D8, D9 |
| holdout | `data/holdout_excel` | 20 workbook + 20 PDF + 20 scan | số đo cuối (chạy 1 lần) |

## Nhóm nội dung × mức khó (Excel dev, không tính `formats`)

| Nhóm | Mức 1 | Mức 2 | Mức 3 | Mức 4 | Tổng |
|---|---|---|---|---|---|
| Knowledge/Text | 2 | 5 | 3 | 3 | 13 |
| Structured | 4 | 11 | 5 | 4 | 24 |
| Semi-structured | 3 | 3 | 4 | 6 | 16 |
| Mixed | 2 | 2 | 4 | 5 | 13 |

## D1: bộ dữ liệu và đáp án

- Mỗi workbook có `<file>.json` cùng thư mục: giá trị, kiểu, chữ hiển thị, công thức, tham chiếu, cấu trúc, bảng / vùng phải tìm thấy và nơi đưa (DB / RAG / Rules / JSON), quan hệ.
- Đáp án được ghi cùng lúc với file và kiểm bằng LibreOffice tính lại (`--check` của từng script).

## D2: Excel cơ bản: giá trị, kiểu dữ liệu, sheet (42 file)

| Bộ | File | Nhóm | Mức | Định dạng |
|---|---|---|---|---|
| core | `A1_社内FAQ.xlsx` | Knowledge/Text | 1 | xlsx |
| core | `A2_倉庫業務マニュアル.xlsx` | Knowledge/Text | 2 | xlsx |
| core | `B1_文具商品マスタ.xlsx` | Structured | 1 | xlsx |
| core | `B2_顧客リスト.xlsx` | Structured | 2 | xlsx |
| core | `C1_印刷簡易見積書.xlsx` | Semi-structured | 1 | xlsx |
| core | `C2_ケータリング請求書.xlsx` | Semi-structured | 2 | xlsx |
| core | `D1_写真スタジオ料金表.xlsx` | Mixed | 1 | xlsx |
| core | `D2_配送料ルール.xlsx` | Mixed | 2 | xlsx |
| d2_basic | `A1_動物病院ご案内.xlsx` | Knowledge/Text | 1 | xlsx |
| d2_basic | `A2_ホテル館内案内.xlsx` | Knowledge/Text | 2 | xlsx |
| d2_basic | `A3_グループホーム運営規程.xlsx` | Knowledge/Text | 3 | xlsx |
| d2_basic | `B1_太陽光発電量ログ.xlsx` | Structured | 1 | xlsx |
| d2_basic | `B2_試薬マスタ.xlsx` | Structured | 2 | xlsx |
| d2_basic | `B3_ベーカリー月次損益.xlsx` | Structured | 3 | xlsx |
| d2_basic | `B4_清掃作業記録.xlsx` | Structured | 4 | xlsx |
| d2_basic | `C1_Translation_Invoice.xlsx` | Semi-structured | 1 | xlsx |
| d2_basic | `C2_リフォーム見積書.xlsx` | Semi-structured | 2 | xlsx |
| d2_basic | `C3_貸会議室利用明細.xlsx` | Semi-structured | 3 | xlsx |
| d2_basic | `D2_フィットネス勤務集計.xlsx` | Mixed | 2 | xlsx |
| d2_basic | `D3_車検整備見積.xlsx` | Mixed | 3 | xlsx |
| d2_basic | `D4_マンション管理費按分.xlsx` | Mixed | 4 | xlsx |
| d2_traps | `A1_特殊文字と空白_備忘録.xlsx` | Knowledge/Text | 2 | xlsx |
| d2_traps | `A2_改訂履歴_隠し行と隠し列.xlsx` | Knowledge/Text | 2 | xlsx |
| d2_traps | `B1_商品区分コード表_NA値.xlsx` | Structured | 2 | xlsx |
| d2_traps | `B2_ロット管理_大きな数値.xlsx` | Structured | 2 | xlsx |
| d2_traps | `B3_月次集計_数値と文字の混在列.xlsx` | Structured | 2 | xlsx |
| d2_traps | `B4_拠点別売上_ずれた表.xlsx` | Structured | 2 | xlsx |
| d2_traps | `B5_日付システム1904.xlsx` | Structured | 2 | xlsx |
| d2_traps | `B6_古い日付と年号境界.xlsx` | Structured | 2 | xlsx |
| d2_traps | `B7_エラー値一覧.xlsx` | Structured | 2 | xlsx |
| d2_traps | `B8_表示と値が違う数値.xlsx` | Structured | 2 | xlsx |
| formats | `A3_コーヒーマシンお手入れガイド.xls` | Knowledge/Text | 3 | xls (BIFF8, Excel 97–2003) |
| formats | `B2_顧客リスト.xls` | Structured | 2 | xls (BIFF8, Excel 97–2003) |
| formats | `B4_アパレル在庫表.xls` | Structured | 4 | xls (BIFF8, Excel 97–2003) |
| formats | `B4_アパレル在庫表_lo-roundtrip.xlsx` | Structured | 4 | xlsx (LibreOffice lưu lại) |
| formats | `C4_空調保守見積書_方眼紙.xls` | Semi-structured | 4 | xls (BIFF8, Excel 97–2003) |
| formats | `C4_空調保守見積書_方眼紙_lo-roundtrip.xlsx` | Semi-structured | 4 | xlsx (LibreOffice lưu lại) |
| formats | `D2_配送料ルール.xlsm` | Mixed | 2 | xlsm (xlsx + VBA) |
| formats | `D3_学習塾料金と割引.xls` | Mixed | 3 | xls (BIFF8, Excel 97–2003) |
| formats | `D4_家具製作見積ルールブック.xls` | Mixed | 4 | xls (BIFF8, Excel 97–2003) |
| formats | `F1_店舗別日次売上_300列.xls` | Structured | 2 | xls (BIFF8, Excel 97–2003) |
| formats | `F1_店舗別日次売上_300列.xlsx` | Structured | 2 | xlsx (xlsxwriter) |

Tính năng có trong các file D2 (số file): 1 bảng từ A1 (4); 1 sheet (3); quy tắc dạng chữ (3); header không ở dòng 1 (3); 0.1+0.2 (3); thời lượng [h]:mm (3); ngày yyyy/mm/dd (2); nhiều sheet (2); dòng ẩn (2); rich text (2); ngày (2); ngày 和暦 (built-in 58) (2); % (2); bool (2); cột ẩn (2); 2 sheet (2); công thức khác sheet (2); số toàn góc trong chữ (2); katakana nửa góc (2); khoảng trắng đầu/cuối (2); ô gộp (2); comment (2); bảng không bắt đầu ở A1 (2); công thức trả "" (2); 1/3 hiển thị làm tròn (2); 12 sheet cùng mẫu (2); dòng trống giữa bảng (2); ngoài vùng in (2); tổng giờ > 24 (2); % 2 số lẻ (2); 1 báo giá / 1 sheet (2); ▲ số âm (2); sheet bị khoá (2); giờ × 24 × đơn giá (2); sheet very hidden (2); chữ dài (1); xuống dòng trong ô (1); sheet ẩn (bản cũ) (1); hyperlink nội bộ (1); header ở dòng 3 (1); mã dạng chữ (1); số nguyên (1); header ở dòng 4 (1); số hiển thị có số 0 ở đầu (1); chữ dạng số (1); ngày 和暦 (format tự khai báo) (1); ô trống (1); sheet ẩn (1); freeze pane (1); autofilter (1); khối thông tin đầu (nhãn: giá trị) (1); 1 bảng hạng mục (1); dòng tổng dưới bảng (1); công thức đơn giản (1); thuế 10% (1); SUMIF (1); 2 thuế suất (8% / 10%) (1); bảng + văn bản trong 1 sheet (1); văn bản tràn sang cột bên (chỉ nằm ở cột A) (1); giá đã gồm thuế (1); bảng ma trận (cross table) (1); header là khoảng giá trị (〜5kg) (1); dòng ẩn (cận trên) (1); named range (1); INDEX/MATCH/COUNTIF (1); IF lồng (1); ký tự đặc biệt ㈱ ㈲ ① 〒 (1); ～ (U+FF5E) và 〜 (U+301C) (1); thời gian h:mm / hh:mm (1); giờ gõ dạng chữ (1); giờ qua nửa đêm (1); ngày lưu dạng chữ nhiều kiểu (1); cột ngày lẫn kiểu (chữ + ngày thật) (1); sheet bị khoá (có mật khẩu) (1); workbook khoá cấu trúc (1); header 2 tầng (1); ngày đổi niên hiệu (1); định dạng 元年 (x-gannen) (1); 和暦 ggge / ge.m.d (1); ngày dạng chữ (1); ①② (1); 50,000 dòng × 12 cột (1); số 0.0 / 0.00 / % (1); đáp án dạng mẫu + checksum (1); số 16 chữ số mất độ chính xác (1); JAN 13 chữ số: số và chữ (1); dạng khoa học 0.00E+00 (1); % có 2 số lẻ (1); chuỗi rỗng vs ô trống (1); ISBLANK (1); so sánh số thực trong công thức (1); số âm (1,000) (1); số âm ▲1,000 (1); tham chiếu 3D giữa sheet (1); ô gộp tiêu đề (1); tên sheet bắt đầu bằng số (1); ngày-giờ yyyy/mm/dd hh:mm (1); header lặp giữa bảng (1); used range tới dòng 10000 (1); COUNTIF / SUMIF (1); tiếng Anh (1); USD $#,##0.00 (1); EUR €#,##0.00 (1); âm trong ngoặc ($...) (1); ngày yyyy-mm-dd (1); số lẻ (0.12 × 12345) (1); tên sheet có khoảng trắng / ký hiệu (1); ngày lưu dạng chữ (1); 〒 ㈱ (1); tham chiếu sheet có dấu nháy (1); ngày-giờ (1); thời gian h:mm (1); số âm (5,000) (1); thời gian hh:mm (1); tham chiếu sang sheet tên có dấu - (1); tên sheet có ký hiệu (1); ▲ gõ dạng chữ (SUM bỏ qua) (1); header 2 tầng gộp ô (1); quy tắc dạng chữ ①②③ (1); 2 bảng cạnh nhau (1); tổng hiển thị ≠ cộng các số hiển thị (1); công thức lấy từ sheet very hidden (1); chữ NA / N/A / n/a / None / NULL / null / nan (1); chữ '#N/A' gõ tay vs ô lỗi thật (1); ô trống thật (1); bảng từ A1 (1); số 15 chữ số (1); số 16–18 chữ số biểu diễn chính xác (2.0251101e16, 1e17) (1); số 17 chữ số gõ vào mất 2 chữ số cuối (1); mã 18–20 chữ số dạng chữ (1); số thực rất nhỏ / rất lớn (1); cột trộn số / chữ (1); số gõ dạng chữ (1); chữ toàn góc số (1); bool thật vs chữ 'TRUE' (1); cột ngày trộn chữ (1); cột số nguyên có ô trống (1); bảng bắt đầu ở E10 (1); cột trống giữa bảng (1); ô lẻ ở xa bảng (1); vùng định dạng dài (used range) (1); hệ ngày 1904 (1); ngày giờ (1); giờ (1); ngày sát biên 1900 (1); ngày trước 1989 (1); ngày sát đổi niên hiệu (1); ngày trước 1900 gõ dạng chữ (1); khoảng trắng đầu / cuối (1); khoảng trắng toàn góc (1); tab (1); xuống dòng (1); chữ dài 3000 ký tự (1); emoji (1); chữ ngoài BMP (1); kana tổ hợp NFD (1); chữ bắt đầu bằng = (1); chữ trông như số (1); chuỗi rỗng (1); 7 loại ô lỗi (1); IFERROR che lỗi (1); ô lỗi trong cột số (1); hiển thị làm tròn (1); số âm ▲ (1); thời lượng > 24 giờ (1); khoa học (1); dòng ẩn liền nhau và rời (1); dòng ẩn do bộ lọc (1); sheet ẩn có dữ liệu (1)

## D3: Excel phức tạp: ô gộp, nhiều bảng, header nhiều cấp, đối tượng (31 file)

| Bộ | File | Nhóm | Mức | Định dạng |
|---|---|---|---|---|
| core | `A3_コーヒーマシンお手入れガイド.xlsx` | Knowledge/Text | 3 | xlsx |
| core | `A4_経費精算規程.xlsx` | Knowledge/Text | 4 | xlsx |
| core | `B3_園芸資材卸価格表.xlsx` | Structured | 3 | xlsx |
| core | `B4_アパレル在庫表.xlsx` | Structured | 4 | xlsx |
| core | `C3_造園工事見積書.xlsx` | Semi-structured | 3 | xlsx |
| core | `C4_空調保守見積書_方眼紙.xlsx` | Semi-structured | 4 | xlsx |
| core | `D3_学習塾料金と割引.xlsx` | Mixed | 3 | xlsx |
| core | `D4_家具製作見積ルールブック.xlsx` | Mixed | 4 | xlsx |
| d3_complex | `A3_農薬散布作業基準.xlsx` | Knowledge/Text | 3 | xlsx |
| d3_complex | `A4_ホテル客室清掃マニュアル.xlsx` | Knowledge/Text | 4 | xlsx |
| d3_complex | `B3_部品寸法検査記録.xlsx` | Structured | 3 | xlsx |
| d3_complex | `B4_生徒名簿_部活動.xlsx` | Structured | 4 | xlsx |
| d3_complex | `B5_ビル清掃_年間作業計画表.xlsx` | Structured | 3 | xlsx |
| d3_complex | `C3_動物病院_診療明細書.xlsx` | Semi-structured | 3 | xlsx |
| d3_complex | `C4_設備定期点検見積書.xlsx` | Semi-structured | 4 | xlsx |
| d3_complex | `C5_オフィス移転_御見積書.xlsx` | Semi-structured | 4 | xlsx |
| d3_complex | `C6_厨房機器リース_御見積書.xlsx` | Semi-structured | 4 | xlsx |
| d3_complex | `C7_展示会ブース施工_御見積書.xlsx` | Semi-structured | 4 | xlsx |
| d3_complex | `D3_農産物出荷実績_ピボット.xlsx` | Mixed | 3 | xlsx |
| d3_complex | `D4_外来予約枠ルール.xlsx` | Mixed | 4 | xlsx |
| d3_complex | `D5_福祉用具レンタル_料金表と規約.xlsx` | Mixed | 4 | xlsx |
| formats | `A3_コーヒーマシンお手入れガイド.xls` | Knowledge/Text | 3 | xls (BIFF8, Excel 97–2003) |
| formats | `B2_顧客リスト.xls` | Structured | 2 | xls (BIFF8, Excel 97–2003) |
| formats | `B4_アパレル在庫表.xls` | Structured | 4 | xls (BIFF8, Excel 97–2003) |
| formats | `B4_アパレル在庫表_lo-roundtrip.xlsx` | Structured | 4 | xlsx (LibreOffice lưu lại) |
| formats | `C4_空調保守見積書_方眼紙.xls` | Semi-structured | 4 | xls (BIFF8, Excel 97–2003) |
| formats | `C4_空調保守見積書_方眼紙_lo-roundtrip.xlsx` | Semi-structured | 4 | xlsx (LibreOffice lưu lại) |
| formats | `D2_配送料ルール.xlsm` | Mixed | 2 | xlsm (xlsx + VBA) |
| formats | `D3_学習塾料金と割引.xls` | Mixed | 3 | xls (BIFF8, Excel 97–2003) |
| formats | `D4_家具製作見積ルールブック.xls` | Mixed | 4 | xls (BIFF8, Excel 97–2003) |
| formats | `F1_店舗別日次売上_300列.xls` | Structured | 2 | xls (BIFF8, Excel 97–2003) |

Tính năng có trong các file D3 (số file): header 2 cấp (6); vùng in (4); 方眼紙 (cột rộng 2.3) (4); comment (3); text box (3); tham chiếu ngược lên ô tóm tắt (3); bản ghi cao 2 dòng (3); 方眼紙 (2); ảnh có chữ (2); ngoài vùng in (2); ô gộp dọc (2); data validation (2); đoạn văn gộp (2); chữ dọc 縦書き (2); màu nền mang nghĩa + chú giải trong sheet (2); gạch ngang = dòng đã huỷ (2); nhóm dòng (outline) thu gọn (2); giá trị trong ô gộp không ở ô trái-trên (2); header 3 cấp (2); ô gộp dọc trong header (2); 2 bảng sát nhau không có cột trống (2); header 2 tầng (2); ≈200 vùng gộp (2); dòng trống có công thức (0 hiện trống) (2); dải tổng ngang (key-value) (2); ô gộp ngang (đoạn văn) (1); tiêu đề mục (1); bảng nằm giữa văn bản (1); nhiều sheet (1); ô gộp nhiều dòng (1); bảng có ô gộp (1); công thức (1); named range (1); tham chiếu khác sheet (1); tiêu đề trên bảng (1); Excel Table (ListObject) (1); structured reference (1); dòng tổng (SUBTOTAL) (1); số lưu dạng chữ (1); 2 bảng cạnh nhau trong 1 sheet (1); SUMIFS (1); ô lỗi #N/A (1); định dạng có điều kiện (1); ô gộp (1); 2 bảng xếp chồng trong 1 sheet (1); tiểu kế từng bảng (1); giảm giá (số âm) (1); khối ghi chú gộp (1); 2 bảng cạnh nhau cùng dòng (1); mọi ô gộp (1); ngoài vùng in (giá vốn) (1); ảnh logo (1); ô lỗi #DIV/0! (1); công thức không lưu kết quả (1); dòng trống trong bảng (1); ngày 和暦 (built-in 58) (1); comment chứa ngoại lệ (1); sheet trợ giúp ẩn (1); INDEX/MATCH (1); IF lồng / MIN (1); công thức khác sheet (1); % (1); nhiều vùng khác loại trong 1 sheet (1); công thức mảng (1); SUMPRODUCT (1); INDEX/MATCH 2 chiều (1); dòng ẩn (giá cũ) (1); ô gộp không đều / lồng nhau (1); ghi chú (legacy note) (1); shape hình chữ nhật có chữ (1); mũi tên connector (1); mũi tên khối (1); nhóm shape (1); ảnh trôi (1); ảnh gắn theo ô (1); ảnh trong ô (Place in cell) (1); nội dung chỉ có trong shape / ảnh (1); freeze panes (1); AVERAGE (1); số thập phân 0.000 / 0.00 (1); furigana (phonetic) (1); số điện thoại dạng chữ (1); tiêu đề gộp trên cả hai bảng (1); ô gộp dọc lồng nhau (大分類 ⊃ 中分類) (1); số dòng gộp không đều (1); ký hiệu ○ / ◎ có chú giải (1); 2 bảng xếp chồng dùng chung cột (1); COUNTA / SUM (1); ô gộp lồng / không đều (1); chữ đỏ = cần chú ý (1); khối đầu gộp ô (1); công thức tổng / thuế (1); ô gộp không đều (1); print titles (1); ngắt trang thủ công (1); header / footer trang in (1); 2 bảng cạnh nhau dùng chung dòng (1); dòng tên nhóm cắt ngang 2 bảng (1); nhãn : giá trị trong khối gộp (1); ≈290 vùng gộp (1); 4 bảng dùng chung dòng (2 trong, 2 ngoài vùng in) (1); nhãn gộp dọc bao cả bảng (1); dòng tên nhóm cắt ngang (1); vùng ngoài vùng in (1); 2 kỳ tính tiền (月額 / 初期) (1); tham chiếu chéo giữa bảng cùng dòng (1); 5 bảng trong 1 sheet (1); lưới cột khác nhau giữa các bảng (1); header 2 tầng gộp ngang (1); ô gộp dọc không đều (1); ghi chú gộp chen giữa bảng (1); bảng tổng hợp tham chiếu xuống tiểu kế (1); số âm (値引) (1); pivot table (1); SUBTOTAL (1); SUMIFS khác sheet (1); ghi chú văn bản (1); định dạng có điều kiện đổi nghĩa (1); threaded comment (có trả lời) (1); legacy note (1); chú giải nghĩa định dạng bằng chữ (1); ≈110 vùng gộp (1); 品目 gộp dọc qua nhiều bản ghi (1); khối văn bản gộp nhiều dòng (1); bảng điều kiện có ô gộp dọc (1); quy tắc nằm trong cột 備考 (1)

## D4: Công thức: công thức gốc, giá trị lưu, tính lại, tham chiếu (30 file)

| Bộ | File | Nhóm | Mức | Định dạng |
|---|---|---|---|---|
| core | `B3_園芸資材卸価格表.xlsx` | Structured | 3 | xlsx |
| core | `B4_アパレル在庫表.xlsx` | Structured | 4 | xlsx |
| core | `C1_印刷簡易見積書.xlsx` | Semi-structured | 1 | xlsx |
| core | `C2_ケータリング請求書.xlsx` | Semi-structured | 2 | xlsx |
| core | `C3_造園工事見積書.xlsx` | Semi-structured | 3 | xlsx |
| core | `C4_空調保守見積書_方眼紙.xlsx` | Semi-structured | 4 | xlsx |
| core | `D2_配送料ルール.xlsx` | Mixed | 2 | xlsx |
| core | `D3_学習塾料金と割引.xlsx` | Mixed | 3 | xlsx |
| core | `D4_家具製作見積ルールブック.xlsx` | Mixed | 4 | xlsx |
| d3_complex | `B3_部品寸法検査記録.xlsx` | Structured | 3 | xlsx |
| d3_complex | `B5_ビル清掃_年間作業計画表.xlsx` | Structured | 3 | xlsx |
| d3_complex | `C3_動物病院_診療明細書.xlsx` | Semi-structured | 3 | xlsx |
| d3_complex | `C4_設備定期点検見積書.xlsx` | Semi-structured | 4 | xlsx |
| d3_complex | `C5_オフィス移転_御見積書.xlsx` | Semi-structured | 4 | xlsx |
| d3_complex | `C6_厨房機器リース_御見積書.xlsx` | Semi-structured | 4 | xlsx |
| d3_complex | `C7_展示会ブース施工_御見積書.xlsx` | Semi-structured | 4 | xlsx |
| d3_complex | `D3_農産物出荷実績_ピボット.xlsx` | Mixed | 3 | xlsx |
| d3_complex | `D5_福祉用具レンタル_料金表と規約.xlsx` | Mixed | 4 | xlsx |
| d4_formula | `A1_団体傷害保険_保険料のご案内.xlsx` | Knowledge/Text | 2 | xlsx |
| d4_formula | `A2_低圧電力需給約款_料金編.xlsx` | Knowledge/Text | 4 | xlsx |
| d4_formula | `B1_送風機_部品構成表.xlsx` | Structured | 1 | xlsx |
| d4_formula | `B2_給与計算一覧_2026年6月.xlsx` | Structured | 2 | xlsx |
| d4_formula | `B3_電力使用量_上期集計.xlsx` | Structured | 3 | xlsx |
| d4_formula | `B4_保険契約台帳_集計.xlsx` | Structured | 4 | xlsx |
| d4_formula | `C2_電気料金請求書_2026年4月分.xlsx` | Semi-structured | 2 | xlsx |
| d4_formula | `C2s_電力料金単価表.xlsx` | Structured | 1 | xlsx |
| d4_formula | `C3_団体所得補償保険_見積書.xlsx` | Semi-structured | 3 | xlsx |
| d4_formula | `C4_工事原価管理表_東町公民館.xlsx` | Semi-structured | 4 | xlsx |
| d4_formula | `D3_販管費_予算実績ダッシュボード_Q1.xlsx` | Mixed | 3 | xlsx |
| d4_formula | `D4_製品原価計算ブック.xlsx` | Mixed | 4 | xlsx |

Tính năng có trong các file D4 (số file): header 2 cấp (6); data validation (5); named range (4); vùng in (4); 方眼紙 (cột rộng 2.3) (4); công thức khác sheet (3); ô gộp (3); tham chiếu ngược lên ô tóm tắt (3); đoạn văn gộp (3); bản ghi cao 2 dòng (3); bảng tra cứu → bảng giao dịch (VLOOKUP) (3); shared formula (3); chuỗi phụ thuộc ≥3 tầng qua nhiều sheet (3); ô gộp dọc (2); thuế 10% (2); ngày 和暦 (built-in 58) (2); text box (2); comment (2); % (2); header 2 tầng (2); ≈200 vùng gộp (2); dòng trống có công thức (0 hiện trống) (2); dải tổng ngang (key-value) (2); SUMIFS khác sheet (2); công thức trả về bool (2); CHOOSE (2); công thức trả về chữ (2); INDIRECT (tên sheet ở ô) (2); LET (2); named formula (2); giá trị lưu cũ (stale, calcMode=manual) (2); công thức (1); tham chiếu khác sheet (1); tiêu đề trên bảng (1); Excel Table (ListObject) (1); structured reference (1); dòng tổng (SUBTOTAL) (1); số lưu dạng chữ (1); 2 bảng cạnh nhau trong 1 sheet (1); SUMIFS (1); ô lỗi #N/A (1); định dạng có điều kiện (1); khối thông tin đầu (nhãn: giá trị) (1); 1 bảng hạng mục (1); dòng tổng dưới bảng (1); công thức đơn giản (1); 2 sheet (1); SUMIF (1); 2 thuế suất (8% / 10%) (1); dòng ẩn (1); 2 bảng xếp chồng trong 1 sheet (1); tiểu kế từng bảng (1); giảm giá (số âm) (1); khối ghi chú gộp (1); 方眼紙 (1); 2 bảng cạnh nhau cùng dòng (1); mọi ô gộp (1); ngoài vùng in (giá vốn) (1); ảnh logo (1); ô lỗi #DIV/0! (1); công thức không lưu kết quả (1); dòng trống trong bảng (1); bảng ma trận (cross table) (1); header là khoảng giá trị (〜5kg) (1); dòng ẩn (cận trên) (1); INDEX/MATCH/COUNTIF (1); IF lồng (1); bool (1); quy tắc dạng chữ (1); nhiều sheet (1); comment chứa ngoại lệ (1); sheet trợ giúp ẩn (1); INDEX/MATCH (1); IF lồng / MIN (1); nhiều vùng khác loại trong 1 sheet (1); công thức mảng (1); SUMPRODUCT (1); INDEX/MATCH 2 chiều (1); dòng ẩn (giá cũ) (1); ảnh có chữ (1); ngoài vùng in (1); header 3 cấp (1); màu nền mang nghĩa + chú giải trong sheet (1); freeze panes (1); AVERAGE (1); số thập phân 0.000 / 0.00 (1); ô gộp dọc trong header (1); ô gộp dọc lồng nhau (大分類 ⊃ 中分類) (1); số dòng gộp không đều (1); ký hiệu ○ / ◎ có chú giải (1); 2 bảng xếp chồng dùng chung cột (1); COUNTA / SUM (1); giá trị trong ô gộp không ở ô trái-trên (1); ô gộp lồng / không đều (1); chữ đỏ = cần chú ý (1); khối đầu gộp ô (1); công thức tổng / thuế (1); 2 bảng sát nhau không có cột trống (1); chữ dọc 縦書き (1); ô gộp không đều (1); print titles (1); ngắt trang thủ công (1); header / footer trang in (1); 2 bảng cạnh nhau dùng chung dòng (1); dòng tên nhóm cắt ngang 2 bảng (1); nhãn : giá trị trong khối gộp (1); ≈290 vùng gộp (1); 4 bảng dùng chung dòng (2 trong, 2 ngoài vùng in) (1); nhãn gộp dọc bao cả bảng (1); dòng tên nhóm cắt ngang (1); vùng ngoài vùng in (1); 2 kỳ tính tiền (月額 / 初期) (1); tham chiếu chéo giữa bảng cùng dòng (1); 5 bảng trong 1 sheet (1); lưới cột khác nhau giữa các bảng (1); header 2 tầng gộp ngang (1); ô gộp dọc không đều (1); ghi chú gộp chen giữa bảng (1); bảng tổng hợp tham chiếu xuống tiểu kế (1); số âm (値引) (1); pivot table (1); nhóm dòng (outline) thu gọn (1); SUBTOTAL (1); ghi chú văn bản (1); ≈110 vùng gộp (1); 品目 gộp dọc qua nhiều bản ghi (1); khối văn bản gộp nhiều dòng (1); bảng điều kiện có ô gộp dọc (1); quy tắc nằm trong cột 備考 (1); công thức trả về chữ (câu văn ghép bằng &/TEXT) (1); named constant (=0.02) (1); sheet ẩn chứa tham số (1); IFERROR che lỗi #N/A (1); chữ so với số trong phép so sánh ("要確認">500000 = TRUE) (1); liên kết ngoài thật (xl/externalLinks), file nguồn vắng mặt (1); công thức trả về chữ lấy số từ file khác (1); TODAY() / NOW() giá trị lưu từ ngày cố định (1); IF(TODAY()>=…) đổi kết quả khi tính lại (1); named range ở sheet ẩn (1); ô gộp chứa công thức (1); chuỗi phụ thuộc file ngoài → ví dụ tính → tổng (1); 1 sheet, 1 bảng từ A1 (1); shared formula (<f t="shared">) (1); tham chiếu tuyệt đối / tương đối trộn (1); IFERROR che #N/A (1); tham chiếu trộn ($A4) (1); số gõ đè lên cột công thức (formula inconsistency) (1); header ở dòng 3 (1); tham chiếu 3-D SUM('4月:9月'!B3) (1); tên cấp sheet và cấp workbook trùng tên (1); nhiều sheet cùng bố cục (1); mảng động UNIQUE / FILTER / SORT (spill) (1); OFFSET trong tên (dynamic named range) (1); SUMIF / SUMIFS / COUNTIF (1); nguồn của liên kết ngoài (1); 1 bảng từ A1 (1); số 2 chữ số thập phân (1); liên kết ngoài thật (file nguồn có trong bộ, đã đổi giá) (1); TODAY() lưu ngày cố định (1); ngày phụ thuộc TODAY() (1); tham chiếu trộn tuyệt đối / tương đối ($C2, $B2) (1); ROUNDDOWN (1); named constant (=0.05) (1); IFERROR che #DIV/0! (1); đoạn ghi chú gộp (1); tham chiếu vòng + tính lặp (iterate) (1); tham chiếu 3-D (1); OFFSET + COUNT (tháng mới nhất) (1); một tổng được tham chiếu ở nhiều nơi (1); mảng động FILTER / SORT (spill nhiều cột) (1); LAMBDA (LibreOffice không hỗ trợ) (1); công thức tham chiếu ô trong vùng spill (1); quy tắc vừa ở dạng chữ vừa ở công thức (1)

## D5: Quan hệ giữa ô, bảng, sheet (21 file)

| Bộ | File | Nhóm | Mức | Định dạng |
|---|---|---|---|---|
| core | `B3_園芸資材卸価格表.xlsx` | Structured | 3 | xlsx |
| core | `C1_印刷簡易見積書.xlsx` | Semi-structured | 1 | xlsx |
| core | `C2_ケータリング請求書.xlsx` | Semi-structured | 2 | xlsx |
| core | `C3_造園工事見積書.xlsx` | Semi-structured | 3 | xlsx |
| core | `C4_空調保守見積書_方眼紙.xlsx` | Semi-structured | 4 | xlsx |
| core | `D3_学習塾料金と割引.xlsx` | Mixed | 3 | xlsx |
| core | `D4_家具製作見積ルールブック.xlsx` | Mixed | 4 | xlsx |
| d3_complex | `B4_生徒名簿_部活動.xlsx` | Structured | 4 | xlsx |
| d3_complex | `C4_設備定期点検見積書.xlsx` | Semi-structured | 4 | xlsx |
| d3_complex | `C5_オフィス移転_御見積書.xlsx` | Semi-structured | 4 | xlsx |
| d3_complex | `C6_厨房機器リース_御見積書.xlsx` | Semi-structured | 4 | xlsx |
| d3_complex | `C7_展示会ブース施工_御見積書.xlsx` | Semi-structured | 4 | xlsx |
| d3_complex | `D3_農産物出荷実績_ピボット.xlsx` | Mixed | 3 | xlsx |
| d4_formula | `A2_低圧電力需給約款_料金編.xlsx` | Knowledge/Text | 4 | xlsx |
| d4_formula | `B2_給与計算一覧_2026年6月.xlsx` | Structured | 2 | xlsx |
| d4_formula | `B3_電力使用量_上期集計.xlsx` | Structured | 3 | xlsx |
| d4_formula | `C1_工事出来高請求書_第3回.xlsx` | Semi-structured | 1 | xlsx |
| d4_formula | `C4_工事原価管理表_東町公民館.xlsx` | Semi-structured | 4 | xlsx |
| d4_formula | `D1_部門別予算実績_2026年度上期.xlsx` | Mixed | 1 | xlsx |
| d4_formula | `D3_販管費_予算実績ダッシュボード_Q1.xlsx` | Mixed | 3 | xlsx |
| d4_formula | `D4_製品原価計算ブック.xlsx` | Mixed | 4 | xlsx |

Tính năng có trong các file D5 (số file): header 2 cấp (5); vùng in (4); tham chiếu ngược lên ô tóm tắt (3); đoạn văn gộp (3); data validation (3); 方眼紙 (cột rộng 2.3) (3); bảng tra cứu → bảng giao dịch (VLOOKUP) (3); shared formula (3); chuỗi phụ thuộc ≥3 tầng qua nhiều sheet (3); ô gộp dọc (2); named range (2); khối thông tin đầu (nhãn: giá trị) (2); thuế 10% (2); công thức khác sheet (2); ngày 和暦 (built-in 58) (2); ô gộp (2); text box (2); comment (2); % (2); 2 bảng sát nhau không có cột trống (2); ≈200 vùng gộp (2); bản ghi cao 2 dòng (2); dòng trống có công thức (0 hiện trống) (2); dải tổng ngang (key-value) (2); SUMIFS khác sheet (2); công thức trả về chữ (2); INDIRECT (tên sheet ở ô) (2); một tổng được tham chiếu ở nhiều nơi (2); công thức (1); tham chiếu khác sheet (1); tiêu đề trên bảng (1); 1 bảng hạng mục (1); dòng tổng dưới bảng (1); công thức đơn giản (1); 2 sheet (1); SUMIF (1); 2 thuế suất (8% / 10%) (1); dòng ẩn (1); 2 bảng xếp chồng trong 1 sheet (1); tiểu kế từng bảng (1); giảm giá (số âm) (1); khối ghi chú gộp (1); 方眼紙 (1); 2 bảng cạnh nhau cùng dòng (1); mọi ô gộp (1); ngoài vùng in (giá vốn) (1); ảnh logo (1); ô lỗi #DIV/0! (1); công thức không lưu kết quả (1); dòng trống trong bảng (1); comment chứa ngoại lệ (1); sheet trợ giúp ẩn (1); INDEX/MATCH (1); IF lồng / MIN (1); nhiều vùng khác loại trong 1 sheet (1); công thức mảng (1); SUMPRODUCT (1); INDEX/MATCH 2 chiều (1); dòng ẩn (giá cũ) (1); ảnh có chữ (1); ngoài vùng in (1); furigana (phonetic) (1); gạch ngang = dòng đã huỷ (1); số điện thoại dạng chữ (1); tiêu đề gộp trên cả hai bảng (1); chữ dọc 縦書き (1); ô gộp không đều (1); print titles (1); ngắt trang thủ công (1); header / footer trang in (1); 2 bảng cạnh nhau dùng chung dòng (1); dòng tên nhóm cắt ngang 2 bảng (1); nhãn : giá trị trong khối gộp (1); ≈290 vùng gộp (1); 4 bảng dùng chung dòng (2 trong, 2 ngoài vùng in) (1); nhãn gộp dọc bao cả bảng (1); dòng tên nhóm cắt ngang (1); vùng ngoài vùng in (1); 2 kỳ tính tiền (月額 / 初期) (1); tham chiếu chéo giữa bảng cùng dòng (1); 5 bảng trong 1 sheet (1); lưới cột khác nhau giữa các bảng (1); header 2 tầng gộp ngang (1); ô gộp dọc không đều (1); ghi chú gộp chen giữa bảng (1); bảng tổng hợp tham chiếu xuống tiểu kế (1); số âm (値引) (1); pivot table (1); nhóm dòng (outline) thu gọn (1); SUBTOTAL (1); ghi chú văn bản (1); liên kết ngoài thật (xl/externalLinks), file nguồn vắng mặt (1); công thức trả về chữ lấy số từ file khác (1); TODAY() / NOW() giá trị lưu từ ngày cố định (1); IF(TODAY()>=…) đổi kết quả khi tính lại (1); named range ở sheet ẩn (1); ô gộp chứa công thức (1); chuỗi phụ thuộc file ngoài → ví dụ tính → tổng (1); IFERROR che #N/A (1); CHOOSE (1); công thức trả về bool (1); tham chiếu trộn ($A4) (1); số gõ đè lên cột công thức (formula inconsistency) (1); header ở dòng 3 (1); tham chiếu 3-D SUM('4月:9月'!B3) (1); tên cấp sheet và cấp workbook trùng tên (1); nhiều sheet cùng bố cục (1); SUMIF tiểu kế theo 区分 (1); dòng điều chỉnh gõ tay (1); tổng ≠ cộng tiểu kế (do điều chỉnh) (1); tham chiếu vòng + tính lặp (iterate) (1); giá trị lưu cũ (stale, calcMode=manual) (1); quan hệ không có công thức (chỉ qua nhãn / ghi chú) (1); dòng tổng gõ tay (1); tổng gõ tay lệch với cộng dòng (1); bảng + ghi chú trong 1 sheet (1); tham chiếu 3-D (1); OFFSET + COUNT (tháng mới nhất) (1); mảng động FILTER / SORT (spill nhiều cột) (1); LET (1); LAMBDA (LibreOffice không hỗ trợ) (1); công thức tham chiếu ô trong vùng spill (1); quy tắc vừa ở dạng chữ vừa ở công thức (1)

## D6: PDF có lớp chữ

- 56 PDF xuất bằng LibreOffice (190 trang), mỗi file có `<file>.pdf.json`: chữ phải có và `absent_in_pdf` (thứ workbook có nhưng PDF không có, theo lý do).

## D7: PDF scan (giả lập)

- 168 file, 3 mức: light, medium, heavy. Tham số và seed cố định.
- File nên in và scan thật: `data/excel_fake/core/C4_空調保守見積書_方眼紙.xlsx`, `data/excel_fake/core/C3_造園工事見積書.xlsx`, `data/excel_fake/core/A4_経費精算規程.xlsx`, `data/excel_fake/core/B4_アパレル在庫表.xlsx`, `data/excel_fake/core/D4_家具製作見積ルールブック.xlsx`, `data/excel_fake/core/B2_顧客リスト.xlsx`

## D8: bộ ba Excel / PDF / scan

- 56 bộ ba trong `pdf/index.json` (`triplets`), mỗi bộ có đường dẫn và đáp án.

## D9: phân loại PDF

- 15 PDF, 64 trang, nhãn từng trang ở `*.labels.json`. Loại trang: native 31, scanned 27, scanned_with_text_layer 3, blank 2, blank_scanned 1

Bỏ qua khi làm PDF: `{'xlsx': 'data/excel_fake/formats/A3_コーヒーマシンお手入れガイド.xls', 'reason': 'định dạng .xls không thuộc phạm vi (chỉ xuất PDF từ .xlsx; nội dung trùng bản .xlsx gốc)'}` (định dạng .xls không thuộc phạm vi (chỉ xuất PDF từ .xlsx; nội dung trùng bản .xlsx gốc)); `{'xlsx': 'data/excel_fake/formats/B2_顧客リスト.xls', 'reason': 'định dạng .xls không thuộc phạm vi (chỉ xuất PDF từ .xlsx; nội dung trùng bản .xlsx gốc)'}` (định dạng .xls không thuộc phạm vi (chỉ xuất PDF từ .xlsx; nội dung trùng bản .xlsx gốc)); `{'xlsx': 'data/excel_fake/formats/B4_アパレル在庫表.xls', 'reason': 'định dạng .xls không thuộc phạm vi (chỉ xuất PDF từ .xlsx; nội dung trùng bản .xlsx gốc)'}` (định dạng .xls không thuộc phạm vi (chỉ xuất PDF từ .xlsx; nội dung trùng bản .xlsx gốc)); `{'xlsx': 'data/excel_fake/formats/B4_アパレル在庫表_lo-roundtrip.xlsx', 'reason': 'cùng nội dung với `B4_アパレル在庫表.xlsx`, PDF đã có từ file đó'}` (cùng nội dung với `B4_アパレル在庫表.xlsx`, PDF đã có từ file đó); `{'xlsx': 'data/excel_fake/formats/C4_空調保守見積書_方眼紙.xls', 'reason': 'định dạng .xls không thuộc phạm vi (chỉ xuất PDF từ .xlsx; nội dung trùng bản .xlsx gốc)'}` (định dạng .xls không thuộc phạm vi (chỉ xuất PDF từ .xlsx; nội dung trùng bản .xlsx gốc)); `{'xlsx': 'data/excel_fake/formats/C4_空調保守見積書_方眼紙_lo-roundtrip.xlsx', 'reason': 'cùng nội dung với `C4_空調保守見積書_方眼紙.xlsx`, PDF đã có từ file đó'}` (cùng nội dung với `C4_空調保守見積書_方眼紙.xlsx`, PDF đã có từ file đó); `{'xlsx': 'data/excel_fake/formats/D2_配送料ルール.xlsm', 'reason': 'định dạng .xlsm không thuộc phạm vi (chỉ xuất PDF từ .xlsx; nội dung trùng bản .xlsx gốc)'}` (định dạng .xlsm không thuộc phạm vi (chỉ xuất PDF từ .xlsx; nội dung trùng bản .xlsx gốc)); `{'xlsx': 'data/excel_fake/formats/D3_学習塾料金と割引.xls', 'reason': 'định dạng .xls không thuộc phạm vi (chỉ xuất PDF từ .xlsx; nội dung trùng bản .xlsx gốc)'}` (định dạng .xls không thuộc phạm vi (chỉ xuất PDF từ .xlsx; nội dung trùng bản .xlsx gốc)); `{'xlsx': 'data/excel_fake/formats/D4_家具製作見積ルールブック.xls', 'reason': 'định dạng .xls không thuộc phạm vi (chỉ xuất PDF từ .xlsx; nội dung trùng bản .xlsx gốc)'}` (định dạng .xls không thuộc phạm vi (chỉ xuất PDF từ .xlsx; nội dung trùng bản .xlsx gốc)); `{'xlsx': 'data/excel_fake/formats/F1_店舗別日次売上_300列.xls', 'reason': 'định dạng .xls không thuộc phạm vi (chỉ xuất PDF từ .xlsx; nội dung trùng bản .xlsx gốc)'}` (định dạng .xls không thuộc phạm vi (chỉ xuất PDF từ .xlsx; nội dung trùng bản .xlsx gốc)); `{'xlsx': 'data/excel_fake/d2_basic/B1_太陽光発電量ログ.xlsx', 'reason': 'PDF native có 2084 trang > 40 (workbook đo tốc độ / dung lượng): không đưa vào bộ PDF'}` (PDF native có 2084 trang > 40 (workbook đo tốc độ / dung lượng): không đưa vào bộ PDF)

## D10

- Không cần dữ liệu riêng: dùng kết quả D2–D9.

## Chưa có, cần Excel thật (Windows)

- File .xlsb (LibreOffice chỉ đọc, không ghi được)
- File do chính Excel lưu ra (calcChain, shared formula, style, định dạng 58 như Excel ghi)
- Pivot đúng kiểu Excel tiếng Nhật (bộ hiện có do LibreOffice tạo: 'Sum - …' thay vì '合計 / …')
- Kiểm LAMBDA khi tính lại (LibreOffice: Err:509), lỗi #SPILL!, toán tử A6#
- Kiểm giá trị sau khi cập nhật liên kết ngoài (LibreOffice headless không mở file nguồn)
- Xác nhận shape, threaded comment, furigana, ảnh trong ô hiển thị đúng trên Excel (tạo bằng sửa XML)
- Macro .xlsm chạy thật
