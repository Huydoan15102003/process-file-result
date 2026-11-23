# Bộ Excel giả cho kế hoạch extraction (D1)

Sinh bằng `bench/make_excel_fake.py`. **Dev**: do agent phát triển tạo (xem `data/_usage.md`). Đáp án của mỗi file nằm ở `<tên file>.json` cùng thư mục, ghi ra cùng lúc với file nên khớp chính xác; đã kiểm bằng LibreOffice tính lại toàn bộ công thức (`--check`).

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

| File | Nhóm | Mức | Nơi đưa | Sheet | Ô | Công thức | Bảng | Nội dung |
|---|---|---|---|---|---|---|---|---|
| `A1_社内FAQ.xlsx` | Knowledge/Text | 1 | RAG | 1 | 65 | 0 | 1 | FAQ nội bộ: 1 sheet, 1 bảng Câu hỏi – Trả lời, một số câu trả lời có xuống dòng trong ô. |
| `A2_倉庫業務マニュアル.xlsx` | Knowledge/Text | 2 | RAG | 5 | 93 | 0 | 5 | Sổ tay nghiệp vụ kho: mục lục có hyperlink tới các sheet, 2 sheet quy trình, bảng thuật ngữ, 1 sheet ẩn chứa bản cũ, 1 dòng ẩn, chữ có định dạng (rich text). |
| `A3_コーヒーマシンお手入れガイド.xlsx` | Knowledge/Text | 3 | RAG | 2 | 45 | 0 | 2 | Hướng dẫn bảo dưỡng máy: tiêu đề mục là ô gộp ngang, các bước là chữ gộp nhiều cột, dòng trống giữa các mục, một bảng nhỏ nằm giữa văn bản, comment chứa điều kiện bổ sung; sheet thứ hai có header 2 cấp. |
| `A4_経費精算規程.xlsx` | Knowledge/Text | 4 | RAG (+ bảng mức phụ cấp → Rules) | 1 | 27 | 0 | 1 | Quy định thanh toán chi phí, bố cục 方眼紙 (32 cột hẹp): các điều khoản là chữ gộp nhiều cột và nhiều dòng, bảng phụ cấp có ô gộp, thông báo sửa đổi chỉ nằm trong text box, sơ đồ quy trình chỉ có trong ảnh, ghi chú nội bộ nằm ngoài vùng in. |
| `B1_文具商品マスタ.xlsx` | Structured | 1 | DB | 1 | 246 | 0 | 1 | Danh mục sản phẩm văn phòng phẩm: 1 sheet, header ở dòng 1, 40 dòng dữ liệu. |
| `B2_顧客リスト.xlsx` | Structured | 2 | DB | 2 | 130 | 0 | 2 | Danh sách khách hàng: tiêu đề ở trên, header ở dòng 4; mã khách hàng là số hiển thị có số 0 ở đầu; mã bưu chính và số điện thoại là chữ; ngày 和暦 (định dạng dựng sẵn 58 và định dạng tự khai báo); %; bool; ô trống; cột ẩn ghi chú nội bộ; sheet ẩn khách ngừng giao dịch. |
| `B3_園芸資材卸価格表.xlsx` | Structured | 3 | DB | 2 | 110 | 45 | 2 | Bảng giá sỉ vật tư làm vườn: header 2 cấp (価格 / 数量別単価), cột カテゴリ gộp dọc nhiều dòng, giá sỉ và giá hội viên là công thức nhân với hệ số đặt ở sheet 「設定」 qua named range. |
| `B4_アパレル在庫表.xlsx` | Structured | 4 | DB | 2 | 231 | 36 | 3 | Tồn kho may mặc: Excel Table (ListObject) có dòng tổng SUBTOTAL và cột tính bằng structured reference; một số 在庫数 nhập dạng chữ nên dòng tổng bị thiếu; bảng tổng hợp theo size đặt cạnh (cách 1 cột trống) dùng SUMIFS; sheet tra giá có ô #N/A; data validation; định dạng có điều kiện. |
| `C1_印刷簡易見積書.xlsx` | Semi-structured | 1 | JSON | 1 | 50 | 8 | 1 | Báo giá in ấn đơn giản: khối thông tin đầu (cặp nhãn – giá trị), 1 bảng hạng mục, 小計 / 消費税 / 合計 là công thức ngay dưới bảng. Không có ô gộp. |
| `C2_ケータリング請求書.xlsx` | Semi-structured | 2 | JSON | 2 | 76 | 15 | 2 | Hoá đơn catering 2 sheet: 「明細」 có thuế suất 8% (đồ ăn) và 10% (thuê dụng cụ, phí dịch vụ) trộn lẫn, 1 dòng ẩn là ghi chú nội bộ; 「請求書」 tổng hợp bằng SUMIF sang sheet 明細, ngày 和暦. |
| `C3_造園工事見積書.xlsx` | Semi-structured | 3 | JSON | 1 | 90 | 13 | 2 | Báo giá thi công cảnh quan 1 sheet: khối đầu dùng ô gộp; 2 bảng xếp chồng (A. 植栽工事, B. 資材・運搬費) có cùng header 2 cấp và tiểu kế riêng; tên hạng mục gộp nhiều cột; dòng giảm giá là số âm; khối ghi chú gộp nhiều dòng; có vùng in. |
| `C4_空調保守見積書_方眼紙.xlsx` | Semi-structured | 4 | JSON | 1 | 157 | 66 | 2 | Báo giá bảo trì điều hoà kiểu 方眼紙 (60 cột hẹp): bảng 「月額保守費」 và 「初期費用」 nằm cạnh nhau trên cùng các dòng, header 2 cấp; mọi ô đều gộp; ô tóm tắt ở trên tham chiếu xuống tổng; bảng giá vốn nội bộ nằm ngoài vùng in; điều kiện chỉ có trong text box; logo là ảnh; 1 comment; 1 ô #DIV/0!; 1 công thức không lưu kết quả. |
| `D1_写真スタジオ料金表.xlsx` | Mixed | 1 | DB (bảng giá) + RAG (lưu ý) | 1 | 25 | 0 | 1 | Bảng giá studio ảnh: 1 bảng giá ở trên, dưới là các dòng lưu ý (※...) viết ở cột A, cách nhau 1 dòng trống. |
| `D2_配送料ルール.xlsx` | Mixed | 2 | DB (ma trận) + Rules (quy tắc, công thức) | 3 | 82 | 4 | 3 | Quy tắc phí giao hàng: bảng ma trận khu vực × khoảng cân nặng, sheet quy tắc viết bằng chữ, sheet ví dụ tính phí bằng công thức INDEX/MATCH/COUNTIF + IF (quy tắc vừa có ở dạng chữ vừa ở dạng công thức). |
| `D3_学習塾料金と割引.xlsx` | Mixed | 3 | DB (học phí) + Rules (giảm giá, cách tính) + RAG (giải thích) | 4 | 111 | 12 | 3 | Học phí trung tâm luyện thi: bảng học phí header 2 cấp và cột 学年 gộp dọc; sheet quy tắc giảm giá (bảng + đoạn giải thích gộp + comment ngoại lệ); sheet tính mẫu dùng INDEX/MATCH qua sheet trợ giúp ẩn, IF lồng và MIN để giới hạn tổng giảm giá. |
| `D4_家具製作見積ルールブック.xlsx` | Mixed | 4 | DB (đơn giá) + Rules (hệ số, cách tính) + RAG (giới thiệu, ngoại lệ, quy trình) | 1 | 76 | 9 | 2 | Sổ quy tắc báo giá đồ gỗ trong 1 sheet: đoạn giới thiệu gộp, bảng đơn giá header 2 cấp, bảng hệ số theo số lượng, khối ví dụ tính có công thức mảng và SUMPRODUCT, data validation chọn chất liệu, các dòng giá cũ bị ẩn, ngoại lệ chỉ trong text box, thời gian sản xuất chỉ trong ảnh, ghi chú lợi nhuận mục tiêu ngoài vùng in. |

## Khó khăn cho công cụ trích xuất, theo file

### A1_社内FAQ.xlsx (Knowledge/Text, mức 1)

Tính năng: 1 sheet, 1 bảng từ A1, chữ dài, xuống dòng trong ô, ngày yyyy/mm/dd

- Mọi công cụ đọc được giá trị.
- Câu trả lời có ký tự xuống dòng (\n): khi chuyển sang CSV/Markdown dễ vỡ dòng; phải giữ nguyên trong ô.
- Khi chia đoạn cho RAG nên giữ mỗi dòng (câu hỏi + câu trả lời) là một đoạn; chia theo số ký tự sẽ cắt rời câu hỏi và câu trả lời.
- Cột ngày: pandas trả Timestamp, calamine trả date; openpyxl trả datetime.

### A2_倉庫業務マニュアル.xlsx (Knowledge/Text, mức 2)

Tính năng: nhiều sheet, sheet ẩn (bản cũ), dòng ẩn, hyperlink nội bộ, rich text, header ở dòng 3

- Sheet ẩn 「旧版_入荷手順」 là bản cũ: công cụ đọc ra như sheet thường; nếu đưa vào RAG sẽ trả lời theo quy trình cũ. Cần đọc trạng thái sheet (openpyxl, calamine có; pandas không).
- Dòng 7 của 「出荷手順」 bị ẩn (bước đã bỏ): pandas và calamine không biết dòng ẩn.
- Hyperlink ở 「目次」: chỉ openpyxl đọc được đích của link; pandas / calamine chỉ có chữ.
- Header bắt đầu ở dòng 3 (dòng 1 là tiêu đề, dòng 2 là ngày cập nhật): pandas mặc định lấy dòng 1 làm header.
- Rich text (một phần chữ in đậm): giá trị chữ không đổi, chỉ mất định dạng.

### A3_コーヒーマシンお手入れガイド.xlsx (Knowledge/Text, mức 3)

Tính năng: ô gộp ngang (đoạn văn), tiêu đề mục, bảng nằm giữa văn bản, comment, header 2 cấp, nhiều sheet

- Đoạn văn gộp B:F: pandas đặt chữ ở cột B, các cột C–F là NaN; nếu không biết vùng gộp sẽ tưởng là bảng 5 cột thưa.
- Cấu trúc mục (1. / 2. / 3.) chỉ nhận ra qua ô gộp, chữ đậm và dòng trống; không công cụ nào trả về 'mục'.
- Bảng 「部品 / 頻度 / 方法」 nằm giữa văn bản: công cụ đoán bảng dễ gộp nó với các đoạn văn trên/dưới.
- Comment ở D15 và B6 chứa điều kiện quan trọng (nước cứng, dùng chất tẩy): chỉ openpyxl đọc comment.
- Sheet 「トラブル対応」 có header 2 cấp (対処 → 利用者 / サービス担当): đọc 1 dòng header sẽ mất tầng trên.

### A4_経費精算規程.xlsx (Knowledge/Text, mức 4)

Tính năng: 方眼紙, ô gộp nhiều dòng, text box, ảnh có chữ, ngoài vùng in, comment, bảng có ô gộp

- Text box chứa thông báo sửa đổi (mức trần khách sạn mới): openpyxl, pandas, calamine đều không đọc; phải đọc XML drawing. Nếu bỏ qua, RAG trả lời theo mức cũ.
- Sơ đồ quy trình chỉ có trong ảnh: không công cụ đọc Excel nào lấy được chữ; cần OCR / VLM.
- 方眼紙: mỗi điều khoản là một ô gộp A:AF qua 2–3 dòng; pandas thấy 32 cột gần như trống.
- Cột AH (ngoài vùng in) là ghi chú nội bộ về khác biệt với quy định cũ: không in ra, không nên đưa vào câu trả lời cho người ngoài.
- Bảng 日当: hàng tiêu đề và cột 役職 là ô gộp; số nằm ở ô trái-trên của từng vùng gộp.

### B1_文具商品マスタ.xlsx (Structured, mức 1)

Tính năng: 1 sheet, 1 bảng từ A1, mã dạng chữ, số nguyên, ngày

- Trường hợp dễ nhất: pandas.read_excel đọc thẳng thành DataFrame.
- Cột 単価 có định dạng #,##0: giá trị là số (1200), chữ hiển thị là 1,200.

### B2_顧客リスト.xlsx (Structured, mức 2)

Tính năng: header ở dòng 4, số hiển thị có số 0 ở đầu, chữ dạng số, ngày 和暦 (built-in 58), ngày 和暦 (format tự khai báo), %, bool, ô trống, cột ẩn, sheet ẩn, freeze pane, autofilter

- 顧客番号 là số 123 với định dạng 00000 → Excel hiển thị 00123. Công cụ trả 123; nếu dùng làm khoá so với hệ thống khác ("00123") sẽ không khớp.
- 郵便番号 / 電話番号 là chữ: phải giữ số 0 ở đầu; nếu đọc qua CSV rồi suy kiểu sẽ mất số 0.
- 取引開始日 dùng định dạng ngày dựng sẵn 58 của Excel tiếng Nhật: openpyxl và pandas(openpyxl) trả số seri (vd 45658), calamine trả ngày.
- 最終取引日 dùng định dạng 和暦 tự khai báo ([$-411]ggge…): openpyxl nhận là ngày.
- Header ở dòng 4: pandas cần header=3.
- Cột J 内部メモ bị ẩn và sheet 「取引停止」 bị ẩn: pandas / calamine không báo cột ẩn; pandas không báo sheet ẩn.
- 取引中 là bool TRUE/FALSE; 割引率 là 0.05 hiển thị 5%.

### B3_園芸資材卸価格表.xlsx (Structured, mức 3)

Tính năng: header 2 cấp, ô gộp dọc, công thức, named range, tham chiếu khác sheet, tiêu đề trên bảng

- Cột カテゴリ gộp dọc: chỉ dòng đầu của mỗi nhóm có giá trị; pandas cho NaN ở các dòng sau, phải fill-down theo vùng gộp.
- Header 2 cấp ở dòng 4–5: đọc 1 dòng header sẽ ra tên cột như 'Unnamed: 5' hoặc mất chữ 価格(円).
- 卸価格 = ROUND(定価*卸掛率,0) với 卸掛率 là named range trỏ sang 設定!B2: pandas / calamine chỉ có giá trị đã lưu; muốn biết quy tắc phải đọc công thức (openpyxl) và named range.
- Sheet 「設定」 là tham số, không phải bảng giá: không nên nhập vào DB như sản phẩm.

### B4_アパレル在庫表.xlsx (Structured, mức 4)

Tính năng: Excel Table (ListObject), structured reference, dòng tổng (SUBTOTAL), số lưu dạng chữ, 2 bảng cạnh nhau trong 1 sheet, SUMIFS, ô lỗi #N/A, data validation, định dạng có điều kiện

- Dòng tổng của Table (SUBTOTAL) nằm ngay dưới dữ liệu: nếu nhập cả sheet vào DB sẽ thành một 'sản phẩm' tên trống.
- 3 ô 在庫数 (F6, F13, F21) là chữ ("6"): Excel vẫn nhân được nên 在庫金額 đúng, nhưng SUBTOTAL bỏ qua chữ nên tổng 在庫数 thiếu 48 (đây là dữ liệu thật của file, không phải lỗi đọc). Công cụ trả str cho các ô này; kiểu cột bị lẫn.
- 在庫金額 dùng structured reference (在庫表[[#This Row],[単価]]): openpyxl trả nguyên chuỗi công thức; muốn biết ô nào phải hiểu cú pháp Table.
- Bảng 「サイズ別集計」 ở cột J–L cùng dòng với Table: pandas gộp cả hai thành một DataFrame có cột trống ở giữa.
- python-calamine đọc được Table theo tên (from_path(..., load_tables=True), get_table_by_name): trả 24 dòng dữ liệu, bỏ header và dòng tổng; openpyxl có ws.tables (chỉ vùng, không tách dữ liệu).
- Sheet 「価格改定」: VLOOKUP không thấy mã → #N/A. openpyxl trả chuỗi '#N/A'; python-calamine 0.9.1 trả chuỗi rỗng (mất lỗi, trông như ô trống).
- Data validation (danh sách 販売中/廃番/予約) chỉ openpyxl đọc.

### C1_印刷簡易見積書.xlsx (Semi-structured, mức 1)

Tính năng: khối thông tin đầu (nhãn: giá trị), 1 bảng hạng mục, dòng tổng dưới bảng, công thức đơn giản, thuế 10%

- Khối đầu (宛先, 見積番号, 発行日) là cặp ô nhãn – giá trị nằm cạnh nhau, không phải bảng: pandas đọc thành các dòng có nhiều NaN.
- Dòng 小計 / 消費税 / 合計 nằm ngay dưới bảng hạng mục và dùng cột 金額: công cụ đoán bảng thường gộp chúng vào bảng như hạng mục.
- Giá trị đã lưu của công thức có sẵn trong file: calamine / pandas đọc được số; openpyxl cần data_only=True.

### C2_ケータリング請求書.xlsx (Semi-structured, mức 2)

Tính năng: 2 sheet, công thức khác sheet, SUMIF, 2 thuế suất (8% / 10%), dòng ẩn, ngày 和暦 (built-in 58)

- Tổng trên 「請求書」 lấy từ sheet 「明細」 bằng SUMIF theo thuế suất: đọc riêng từng sheet thì không biết quan hệ; cần đọc công thức.
- Thuế không cố định 10%: phải tách theo thuế suất in trên từng dòng (8% và 10%).
- Dòng 9 của 「明細」 bị ẩn (ghi chú nội bộ, không có tiền): pandas / calamine đọc như một dòng hạng mục.
- 請求日 dùng định dạng ngày 58: openpyxl trả số seri.

### C3_造園工事見積書.xlsx (Semi-structured, mức 3)

Tính năng: ô gộp, header 2 cấp, 2 bảng xếp chồng trong 1 sheet, tiểu kế từng bảng, giảm giá (số âm), khối ghi chú gộp, vùng in

- Hai bảng có cùng header, xếp chồng, cách nhau 1 dòng trống: công cụ đoán bảng hoặc gộp làm một, hoặc tách sai ở dòng trống; tiểu kế của bảng A dễ bị coi là hạng mục.
- 品名 gộp B:D, 規格 gộp E:F: pandas cho NaN ở cột C, D, F.
- 値引き là số âm có định dạng -¥: phải giữ dấu âm; tổng sau giảm giá = A + B + 値引き.
- Khối 備考 gộp A:I qua 3 dòng chứa điều kiện (hiệu lực 30 ngày, không gồm cây chết sau bàn giao): là văn bản, không phải hạng mục.

### C4_空調保守見積書_方眼紙.xlsx (Semi-structured, mức 4)

Tính năng: 方眼紙, 2 bảng cạnh nhau cùng dòng, header 2 cấp, mọi ô gộp, tham chiếu ngược lên ô tóm tắt, ngoài vùng in (giá vốn), text box, ảnh logo, comment, ô lỗi #DIV/0!, công thức không lưu kết quả, dòng trống trong bảng, ngày 和暦 (built-in 58)

- Hai bảng (月額 bên trái A:S, 初期 bên phải U:AN) dùng chung dòng 19–27: mọi công cụ đọc theo dòng đều trộn hạng mục của hai bảng vào một dòng. Đây là lỗi 'gộp khối' điển hình.
- Mỗi giá trị nằm ở ô trái-trên của vùng gộp 3–10 cột: pandas thấy bảng 60 cột thưa.
- Bảng 原価 (AP:BH) nằm ngoài vùng in A1:AN46: không có trên bản PDF; là dữ liệu nội bộ (giá vốn, lãi gộp).
- Ô BG31 (粗利率 tổng) có công thức nhưng không lưu kết quả: calamine / pandas / openpyxl(data_only) trả rỗng; LibreOffice tính lại sẽ ra số.
- BG28: hạng mục miễn phí (単価 0) → 粗利率 = #DIV/0!. openpyxl trả '#DIV/0!'; python-calamine 0.9.1 trả chuỗi rỗng.
- Điều kiện báo giá (hiệu lực, phạm vi) chỉ có trong text box: không công cụ nào trong 3 công cụ chính đọc được.
- Ô tóm tắt 月額合計 / 初期費用合計 ở dòng 9 là công thức trỏ xuống dòng 31: cùng một số xuất hiện 2 lần; không được cộng đôi.
- 発行日 dùng định dạng ngày 58: openpyxl trả số seri.

### D1_写真スタジオ料金表.xlsx (Mixed, mức 1)

Tính năng: bảng + văn bản trong 1 sheet, văn bản tràn sang cột bên (chỉ nằm ở cột A), giá đã gồm thuế

- pandas đọc các dòng lưu ý như dòng dữ liệu của bảng (cột プラン có chữ dài, các cột khác NaN).
- Chữ lưu ý hiển thị tràn sang B–C nhưng thật ra chỉ nằm ở ô A: đúng với mọi công cụ, chỉ cần không suy ra cột.
- Cần tách tại dòng trống: phần trên vào DB, phần dưới vào RAG.

### D2_配送料ルール.xlsx (Mixed, mức 2)

Tính năng: bảng ma trận (cross table), header là khoảng giá trị (〜5kg), dòng ẩn (cận trên), named range, INDEX/MATCH/COUNTIF, IF lồng, bool, quy tắc dạng chữ, nhiều sheet

- Bảng ma trận: header cột là khoảng cân nặng (〜2kg …), header dòng là khu vực; muốn vào DB phải chuyển thành dạng dài (khu vực, cận trên, phí).
- Dòng 2 (ẩn) chứa cận trên dạng số 2/5/10/20 mà công thức dùng; chữ 〜5kg chỉ để người đọc. Công cụ không báo dòng ẩn sẽ tưởng là một khu vực tên trống.
- Quy tắc 'trên 10.000 yên miễn phí', 'đảo xa +1.000', 'hàng lạnh +300' có cả ở dạng chữ (sheet ルール) và trong công thức (sheet 計算例): chỉ đọc giá trị sẽ mất phần công thức.
- Named range 送料_本体 / 送料_地域 / 送料_上限: chỉ openpyxl đọc được định nghĩa.

### D3_学習塾料金と割引.xlsx (Mixed, mức 3)

Tính năng: header 2 cấp, ô gộp dọc, comment chứa ngoại lệ, đoạn văn gộp, sheet trợ giúp ẩn, INDEX/MATCH, IF lồng / MIN, công thức khác sheet, %

- Bảng 月謝: 学年 gộp dọc (小学生 / 中学生 / 高校生) và header 2 cấp (月謝（税込）→ 週1/週2/週3): cần fill-down và ghép header.
- Quy tắc giảm giá nằm ở 3 nơi: bảng 割引 (tỷ lệ), đoạn giải thích gộp (chỉ áp cho 月謝, không áp cho 教材費), comment ở C4 (ngoại lệ: anh chị em chỉ tính từ người thứ hai). Chỉ đọc giá trị ô sẽ mất comment.
- Sheet 「_lookup」 ẩn là bảng trợ giúp (khoá 学年+コース) cho MATCH, không phải dữ liệu nghiệp vụ.
- Tổng giảm giá bị giới hạn 15% bằng MIN trong công thức, không có chữ nào ghi điều này ngoài công thức → chỉ công cụ đọc công thức (openpyxl) mới thấy.

### D4_家具製作見積ルールブック.xlsx (Mixed, mức 4)

Tính năng: nhiều vùng khác loại trong 1 sheet, header 2 cấp, công thức mảng, SUMPRODUCT, INDEX/MATCH 2 chiều, data validation, dòng ẩn (giá cũ), text box, ảnh có chữ, ngoài vùng in, đoạn văn gộp

- Một sheet có 5 loại nội dung (văn bản, bảng giá, bảng quy tắc, ví dụ tính, ghi chú): công cụ đọc theo bảng coi cả sheet là một bảng.
- Dòng 13–15 ẩn là đơn giá năm 2024: nếu không đọc trạng thái dòng ẩn sẽ nhập 2 bộ giá cho cùng hạng mục.
- F27 là công thức mảng {=SUM(D23:D25*E23:E25)}: openpyxl trả ArrayFormula (phải lấy .text); calamine/pandas chỉ có giá trị.
- Thời gian sản xuất (設計 3 ngày, 製作 10 ngày, 納品 2 ngày) chỉ có trong ảnh: cần OCR / VLM.
- Ngoại lệ 'kích thước đặc biệt báo giá riêng, phụ phí 20%' chỉ có trong text box.
- Cột K (ngoài vùng in) ghi lợi nhuận mục tiêu nội bộ: không đưa vào câu trả lời cho khách.
- B22 có data validation (オーク / ウォールナット / パイン) và là đầu vào của INDEX/MATCH.

## Cấu trúc file đáp án (.json)

- `group`, `level`, `route`, `features`, `tool_notes`: phân loại và ghi chú.
- `sheets[]`: `state` (visible/hidden), `print_area`, `hidden_rows`, `hidden_cols`, `merged`, `images` (vị trí + nội dung chữ trong ảnh), `textboxes`, `comments`, `validations`, `hyperlinks`, `excel_tables`, `cells[]`.
- `cells[]`: `addr`, `type` (number/text/date/bool/error/formula_no_cached_value), `value`, `display` (chữ Excel hiển thị), `number_format`, `serial` (ngày dạng số seri), `formula`, `refs` (ô / vùng / tên mà công thức tham chiếu), `merged` (vùng gộp mà ô là góc trái-trên), `value_if_recalculated`.
- `tables[]`: bảng người đọc phải tìm thấy: `range`, `header_rows`, `columns` (header nhiều cấp nối bằng `/`), `data_rows`, `route`, `note`.
- `regions[]`: các vùng khác bảng (khối đầu, tổng, văn bản, text box, ảnh, vùng nội bộ) và nơi đưa.
- `relations[]`: ô tổng / ô tính ← các ô nguồn, kèm ý nghĩa.
- `named_ranges[]`.
