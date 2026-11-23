# Bộ Excel giả: công thức (D4) và quan hệ (D5)

Sinh bằng `bench/make_excel_fake_d4.py` (dùng bộ ghi của `bench/make_excel_fake.py`). **Dev**: do agent phát triển tạo (xem `data/_usage.md`). Đáp án của mỗi file ở `<tên file>.json`, ghi cùng lúc với file nên khớp chính xác. `--check` mở từng file trong LibreOffice 2 lần: **luôn tính lại** (so với `display_if_recalculated` / `recalc_rule`, nếu không có thì `display`) và **không tính lại** (so với `display` = giá trị lưu), và đọc giá trị lưu + chữ công thức bằng openpyxl.

Mức độ khó và nơi đưa dữ liệu giống bộ chính (`data/excel_fake/core/README.md`).

## Ngày trong kế hoạch

- **D4** – D4: đọc công thức, kiểm giá trị lưu so với tính lại (tất định)
- **D5** – D5: quan hệ giữa các ô / bảng (ô tổng ← nguồn, chuỗi phụ thuộc, bảng tra cứu)

## Danh sách file

| File | Nhóm | Mức | Ngày | Nơi đưa | Sheet | Ô | Công thức | Stale | Volatile | Liên kết ngoài | Độ sâu max | Nội dung |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `A1_団体傷害保険_保険料のご案内.xlsx` | Knowledge/Text | 2 | D4 | RAG (văn bản) + Rules (cách tính, bảng hệ số) | 2 | 50 | 12 | 0 | 0 | 0 | 2 | Tài liệu hướng dẫn phí bảo hiểm tai nạn tập thể: các câu văn trong sheet 「ご案内」 là công thức ghép chữ (="..."&TEXT(...)&"...") lấy số từ sheet ẩn 「料率」 và hằng số đặt tên; bảng ví dụ tính có IFERROR che lỗi #N/A thành chữ 「要確認」 và cột bool là công thức so sánh. |
| `A2_低圧電力需給約款_料金編.xlsx` | Knowledge/Text | 4 | D4, D5 | RAG (điều khoản) + Rules (ví dụ tính) | 2 | 23 | 10 | 0 | 3 | 1 | 2 | Điều khoản cung cấp điện (phần giá): mỗi điều là ô gộp, câu chữ là công thức ghép số lấy qua liên kết ngoài tới 「電力料金単価マスタ.xlsx」 (file nguồn KHÔNG có trong bộ); ô 確認日 = TODAY(), 最終更新 = NOW(), 適用料金 = IF(TODAY()>=改定日, …) đã lưu ngày 2026/03/15 nên giá trị lưu là bảng giá cũ. |
| `B1_送風機_部品構成表.xlsx` | Structured | 1 | D4 | DB | 1 | 126 | 40 | 0 | 0 | 0 | 2 | Bảng định mức vật tư (BOM) của quạt thổi cỡ nhỏ: 1 sheet, 1 bảng từ A1, 20 dòng; cột 金額 và 構成比 là công thức điền xuống, lưu dạng shared formula như Excel (chỉ ô đầu có chữ công thức), 構成比 dùng tham chiếu tuyệt đối + tương đối ($E$2:$E$21 và E2). |
| `B2_給与計算一覧_2026年6月.xlsx` | Structured | 2 | D4, D5 | DB | 2 | 132 | 66 | 0 | 0 | 0 | 4 | Bảng tính lương tháng: sheet 「社員マスタ」 là bảng tra cứu, sheet 「給与計算」 lấy 氏名 / 等級 / 基本給 bằng VLOOKUP bọc IFERROR (mã E099 không có trong master → 「未登録」 / 0), 役職手当 bằng CHOOSE theo 等級, cột bool 残業45h超; các cột điền xuống lưu dạng shared formula; một ô 残業代 bị gõ đè số tay lên cột công thức. |
| `B3_電力使用量_上期集計.xlsx` | Structured | 3 | D4, D5 | DB (số theo tháng) + Rules (đơn giá) | 8 | 128 | 41 | 0 | 0 | 0 | 4 | Điện năng tiêu thụ theo cơ sở: 6 sheet tháng (4月〜9月) cùng bố cục, sheet 「上期集計」 cộng bằng tham chiếu 3-D SUM('4月:9月'!B3), chọn tháng bằng INDIRECT; đơn giá là tên 電力単価 ở cấp workbook (設定!B2) và một tên cùng tên ở cấp sheet 「9月」 (設定!B3, đơn giá mới); chuỗi phụ thuộc tháng → tổng tháng → tổng kỳ → so với năm trước. |
| `B4_保険契約台帳_集計.xlsx` | Structured | 4 | D4 | DB (sổ hợp đồng) + Rules (cách tổng hợp) | 2 | 115 | 10 | 4 | 0 | 0 | 2 | Sổ hợp đồng bảo hiểm phi nhân thọ + sheet tổng hợp: UNIQUE / FILTER / SORT (mảng động, spill), LET, COUNTA trên tên động OFFSET; file lưu ở chế độ tính tay (calcMode=manual) sau khi sửa phí của 1 hợp đồng nên các ô tổng hợp đang lưu số CŨ (stale). |
| `C1_工事出来高請求書_第3回.xlsx` | Semi-structured | 1 | D5 | JSON | 1 | 66 | 13 | 0 | 0 | 0 | 5 | Hoá đơn theo khối lượng hoàn thành (xây dựng): khối thông tin đầu, 1 bảng 工種; tiểu kế 建築 / 設備 bằng SUMIF, dòng 端数調整 là số gõ tay nên tổng in ra ≠ tổng các tiểu kế; tổng thuế được tham chiếu lại ở ô tóm tắt đầu trang và ô お振込金額 cuối trang (một số xuất hiện 3 lần). |
| `C2s_電力料金単価表.xlsx` | Structured | 1 | D4 | DB | 1 | 18 | 0 | 0 | 0 | 0 | 0 | File nguồn của liên kết ngoài trong C2: 1 bảng đơn giá điện. Giá 昼間 đã được sửa (31.20 → 32.05) SAU khi C2 được lưu, nên giá trị lưu trong C2 khác file này. |
| `C2_電気料金請求書_2026年4月分.xlsx` | Semi-structured | 2 | D4 | JSON | 2 | 55 | 20 | 0 | 2 | 1 | 6 | Hoá đơn tiền điện 2 sheet: đơn giá lấy qua liên kết ngoài tới 「C2s_電力料金単価表.xlsx」 (có trong bộ, nhưng đã đổi giá sau khi lưu → giá trị lưu cũ so với nguồn), 使用量 lấy từ sheet 「使用量明細」 bằng tham chiếu trộn ($B2), 発行日 = TODAY() và お支払期限 = 発行日+30 lưu từ ngày 2026/05/08. |
| `C3_団体所得補償保険_見積書.xlsx` | Semi-structured | 3 | D4 | JSON | 1 | 39 | 7 | 0 | 0 | 0 | 6 | Báo giá bảo hiểm bù thu nhập tập thể: bảng 3 プラン header 2 cấp (ô gộp); khối báo giá chọn プラン bằng CHOOSE, giảm giá tập thể dùng named constant 団体割引率 (=0.05), 年間保険料 là named formula 年払保険料, 前年比 dùng IFERROR che #DIV/0! (hợp đồng mới) thành chữ; bảo hiểm không chịu thuế tiêu dùng. |
| `C4_工事原価管理表_東町公民館.xlsx` | Semi-structured | 4 | D4, D5 | JSON + Rules | 4 | 125 | 32 | 12 | 0 | 0 | 8 | Bảng quản lý giá thành công trình: 3 sheet chi tiết theo hạng mục (cột 金額 là shared formula), sheet 「原価管理」 lấy tổng từng sheet bằng INDIRECT (tên sheet ở cột B); 予備費 là tham chiếu vòng (5% của tổng gồm cả chính nó, bật tính lặp); file lưu ở chế độ tính tay sau khi sửa số lượng ở 「躯体工事」 nên các ô phụ thuộc đang lưu số cũ (stale). |
| `D1_部門別予算実績_2026年度上期.xlsx` | Mixed | 1 | D5 | DB (bảng) + RAG (ghi chú) | 1 | 44 | 0 | 0 | 0 | 0 | 0 | Bảng ngân sách – thực tế theo phòng ban, dán dạng GIÁ TRỊ từ hệ thống kế toán (không có công thức): 差異, 達成率 và dòng 合計 chỉ là số; quan hệ (合計 = cộng, 差異 = 予算 − 実績, 達成率 = 実績 ÷ 予算) chỉ có trong nhãn và các dòng ghi chú bên dưới. 合計 của cột 実績 gõ tay lệch 50,000 so với tổng các dòng. |
| `D3_販管費_予算実績ダッシュボード_Q1.xlsx` | Mixed | 3 | D4, D5 | DB (giao dịch, ngân sách) + Rules (cách tổng hợp) + RAG (nhận xét) | 7 | 244 | 101 | 0 | 0 | 0 | 5 | Báo cáo chi phí bán hàng & quản lý quý 1: 仕訳明細 (giao dịch, 費目名 tra từ 費目マスタ) → 3 sheet tháng (SUMIFS) → 「四半期集計」 (3-D SUM('4月:6月'!D4)) → 「ダッシュボード」 (tỷ lệ tiêu ngân sách, tháng mới nhất bằng OFFSET + COUNT); tổng quý được dùng ở nhiều nơi; đoạn nhận xét gộp. |
| `D4_製品原価計算ブック.xlsx` | Mixed | 4 | D4, D5 | DB (đơn giá, BOM) + Rules (cách tính) + RAG (quy tắc chữ) | 4 | 114 | 16 | 0 | 0 | 0 | 7 | Sổ tính giá thành sản phẩm: 部品単価 (bảng tra cứu) → BOM (giao dịch) → 原価計算: chọn sản phẩm, FILTER lấy các dòng BOM (spill 2 cột), VLOOKUP đơn giá trên các dòng spill, 加工費 bằng LET, giá bán tham khảo bằng LAMBDA (LibreOffice không hỗ trợ), danh sách linh kiện SORT theo đơn giá; sheet 「計算ルール」 viết cùng quy tắc bằng chữ. |

## Khó khăn cho công cụ trích xuất, theo file (hành vi đã chạy thử)

### A1_団体傷害保険_保険料のご案内.xlsx (Knowledge/Text, mức 2, D4)

Tính năng: công thức trả về chữ (câu văn ghép bằng &/TEXT), named constant (=0.02), named range, sheet ẩn chứa tham số, IFERROR che lỗi #N/A, công thức trả về bool, chữ so với số trong phép so sánh ("要確認">500000 = TRUE)

- A4–A6, A16 là công thức trả về chữ: openpyxl(data_only=False) trả chuỗi công thức (="保険料は…"&TEXT(基本保険料,"#,##0")&…); data_only=True, pandas, python-calamine trả câu hoàn chỉnh đã lưu. Cho RAG dùng câu đã lưu; quy tắc (số lấy từ đâu) chỉ có trong công thức.
- 事務手数料率 là named constant (refers_to = 0.02, không trỏ vào ô nào): openpyxl wb.defined_names['事務手数料率'].attr_text = '0.02'; pandas / calamine không đọc tên.
- C14: VLOOKUP không thấy 区分 E → #N/A, IFERROR đổi thành chữ 「要確認」: mọi công cụ trả chuỗi '要確認', không ai biết đã có lỗi; cột 年間保険料 lẫn kiểu (số + chữ).
- D14 = C14>500000 trả TRUE vì chữ luôn lớn hơn số (Excel và LibreOffice đều vậy; LibreOffice tính lại cũng ra TRUE): bool sai nghĩa nghiệp vụ, đúng theo công thức.
- Sheet 「料率」 bị ẩn nhưng là nguồn của mọi số trong câu văn: openpyxl sheet_state='hidden', calamine sheets_metadata có visible; pandas không báo.

### A2_低圧電力需給約款_料金編.xlsx (Knowledge/Text, mức 4, D4, D5)

Tính năng: liên kết ngoài thật (xl/externalLinks), file nguồn vắng mặt, công thức trả về chữ lấy số từ file khác, TODAY() / NOW() giá trị lưu từ ngày cố định, IF(TODAY()>=…) đổi kết quả khi tính lại, named range ở sheet ẩn, ô gộp chứa công thức, chuỗi phụ thuộc file ngoài → ví dụ tính → tổng

- Liên kết ngoài thật: xl/externalLinks/externalLink1.xml + rels Target='電力料金単価マスタ.xlsx' (TargetMode External). openpyxl(data_only=False) trả công thức dạng ='[1]単価'!C2 trong chuỗi (chỉ số [1], không có tên file); tên file nằm ở wb._external_links[0].file_link.Target. pandas / calamine trả giá trị lưu, không biết có liên kết.
- File nguồn vắng mặt: mọi công cụ đọc (openpyxl data_only, pandas, calamine) vẫn trả giá trị lưu. LibreOffice --convert-to (chế độ luôn tính lại) KHÔNG mở file nguồn, dùng bảng cache trong externalLink1.xml → ra cùng số; ở chế độ không tính lại dùng giá trị lưu trong ô. Excel thật: hỏi cập nhật liên kết; nếu cập nhật mà không thấy file thì báo lỗi và giữ giá trị cũ.
- B2 = TODAY(), B4 = NOW(): giá trị lưu là 2026/03/15 (17:42). openpyxl data_only / pandas / calamine trả ngày lưu; LibreOffice tính lại ra ngày hôm nay.
- B3 = IF(TODAY()>=改定日,…): giá trị lưu 「2025年度料金」 (lưu trước 2026/04/01); tính lại vào ngày kiểm (sau 2026/04/01) ra 「2026年4月改定料金」. Đây là trường hợp giá trị lưu ≠ tính lại mà không có gì sai trong file.
- Câu điều khoản (A8, A10, A12) là công thức nằm ở ô trái-trên của vùng gộp A:H qua 2 dòng: data_only cho câu hoàn chỉnh; nếu file nguồn đổi giá thì câu trong RAG sẽ cũ cho tới khi cập nhật liên kết.
- Sheet 「設定」 ẩn chứa 改定日 (named range): pandas không báo sheet ẩn.

### B1_送風機_部品構成表.xlsx (Structured, mức 1, D4)

Tính năng: 1 sheet, 1 bảng từ A1, shared formula (<f t="shared">), tham chiếu tuyệt đối / tương đối trộn, %

- Cột 金額 (E2:E21) và 構成比 (F2:F21) lưu dạng shared formula: trong XML chỉ E2 có <f t="shared" ref="E2:E21" si="0">C2*D2</f>, E3…E21 chỉ có <f t="shared" si="0"/>. openpyxl(data_only=False) tự dịch công thức cho ô con: E3 → '=C3*D3', F3 → '=E3/SUM($E$2:$E$21)' (giữ phần tuyệt đối). Bộ đọc tự viết bằng XML mà chỉ lấy chữ trong <f> sẽ thấy ô con không có công thức.
- Giá trị lưu có ở mọi ô (kể cả ô con): data_only / pandas / calamine đọc được số. calamine trả float (2480.0), pandas(openpyxl) trả int.
- 構成比 là tỷ lệ 0.059… hiển thị 5.9%: công cụ trả số thập phân, không phải chữ '5.9%'.
- LibreOffice tính lại shared formula đúng (F hiển thị giống giá trị lưu).

### B2_給与計算一覧_2026年6月.xlsx (Structured, mức 2, D4, D5)

Tính năng: bảng tra cứu → bảng giao dịch (VLOOKUP), IFERROR che #N/A, CHOOSE, công thức trả về bool, công thức trả về chữ, shared formula, tham chiếu trộn ($A4), số gõ đè lên cột công thức (formula inconsistency), header ở dòng 3

- 給与計算!B:D tra 社員マスタ bằng VLOOKUP bọc IFERROR: E099 không có trong master → B12 = '未登録', C12 = D12 = 0. Mọi công cụ trả giá trị đã che, không thấy lỗi; quan hệ bảng tra cứu → bảng giao dịch chỉ đọc được từ công thức (openpyxl data_only=False).
- G8 là số 70,000 gõ đè lên cột công thức =ROUND(D/160*1.25*F,0) (theo công thức sẽ ra 71,484): openpyxl(data_only=False) trả int 70000 thay vì chuỗi công thức; data_only / pandas / calamine trả 70000 như các ô khác. Chỉ so sánh với công thức của các ô cùng cột mới phát hiện được (phép kiểm tất định D4). LibreOffice tính lại cũng giữ 70,000 vì ô không có công thức.
- Cột B, C, D, E, H, I và G (2 nhóm G4:G7, G9:G12 vì G8 cắt ngang) là shared formula: openpyxl dịch đúng công thức cho ô con (B5 → '=IFERROR(VLOOKUP($A5,…') ; tham chiếu trộn $A5 giữ đúng phần tuyệt đối.
- E = IF(C=0,0,CHOOSE(C,0,15000,30000,50000)): bảng phụ cấp theo 等級 chỉ nằm trong công thức, không có ô nào chứa bảng này.
- I (45h超) là bool từ công thức: data_only / pandas / calamine trả True/False; LibreOffice hiển thị TRUE/FALSE.
- Header ở dòng 3, dòng 13 là tổng.

### B3_電力使用量_上期集計.xlsx (Structured, mức 3, D4, D5)

Tính năng: tham chiếu 3-D SUM('4月:9月'!B3), INDIRECT (tên sheet ở ô), tên cấp sheet và cấp workbook trùng tên, named range, chuỗi phụ thuộc ≥3 tầng qua nhiều sheet, nhiều sheet cùng bố cục, data validation

- 上期集計!B4:C6 dùng tham chiếu 3-D =SUM('4月:9月'!B3): openpyxl trả nguyên chuỗi; muốn biết nguồn phải hiểu '4月:9月' là dải sheet theo THỨ TỰ sheet trong file (thêm sheet vào giữa sẽ đổi kết quả). Giá trị lưu đọc được ở mọi công cụ; LibreOffice tính lại ra cùng số.
- B13, B14 = INDIRECT("'"&B12&"'!B6"): phân tích tĩnh chỉ thấy ô B12; ô thật sự dùng ('7月'!B6) chỉ biết khi tính (ghi ở resolved_refs). Đổi B12 sang tháng khác thì giá trị đổi, công thức không đổi.
- Tên 電力単価 có 2 định nghĩa: cấp workbook (設定!$B$2 = 27.50) và cấp sheet 「9月」 (設定!$B$3 = 29.00). Công thức ở mọi sheet tháng giống hệt nhau (=ROUND(B3*電力単価,0)) nhưng 9月 dùng đơn giá khác. openpyxl: wb.defined_names chỉ có bản workbook; bản cấp sheet nằm ở wb['9月'].defined_names. Bộ đọc chỉ xem wb.defined_names sẽ tính sai 9月.
- Chuỗi phụ thuộc: tháng!C3 (1) → tháng!C6 / 上期集計!C4 (2) → 上期集計!C7 (3) → 上期集計!B10 前年比 (4).
- calamine / pandas không đọc tên, không đọc công thức: chỉ có số đã lưu.

### B4_保険契約台帳_集計.xlsx (Structured, mức 4, D4)

Tính năng: mảng động UNIQUE / FILTER / SORT (spill), LET, OFFSET trong tên (dynamic named range), named formula, giá trị lưu cũ (stale, calcMode=manual), SUMIF / SUMIFS / COUNTIF

- File lưu ở calcMode=manual: openpyxl wb.calculation.calcMode = 'manual' (đọc được); lưu ý openpyxl báo fullCalcOnLoad=True ngay cả khi XML không có thuộc tính này (giá trị mặc định của openpyxl), không dùng được để biết file có tính lại khi mở hay không.
- 契約一覧!D7 đã sửa 168,000 → 182,000 sau lần tính cuối (comment ở D7): B4, B5, B11 và ô spill I12 đang lưu số cũ. openpyxl data_only / pandas / calamine đều trả số cũ (B4 = 1,708,000; tính lại = 1,722,000). Chỉ tính lại (LibreOffice chế độ luôn tính lại) mới thấy lệch → phép kiểm 'giá trị lưu so với tính lại'.
- A8, D8, I8 là mảng động (UNIQUE / FILTER / SORT(FILTER)) có cm="1" và metadata.xml: openpyxl(data_only=False) trả ArrayFormula (ref = vùng spill, text = '=_xlfn.UNIQUE(…)' có tiền tố _xlfn./_xlws.), các ô còn lại trong vùng spill là giá trị thường (không công thức). pandas / calamine chỉ có giá trị; không ai cho biết A9:A11 là kết quả spill chứ không phải dữ liệu nhập.
- LibreOffice 26.2 hỗ trợ UNIQUE / FILTER / SORT / LET. Ở chế độ 'không tính lại' LibreOffice vẫn tính lại công thức mảng khi mở: I12 hiện 182,000 (mới) trong khi ô SUMIF thường B4 vẫn giữ số cũ.
- B5 dùng LET với tham số _xlpm.total / _xlpm.n: openpyxl trả nguyên chuỗi có tiền tố (=_xlfn.LET(_xlpm.total,…)); Excel hiển thị =LET(total,…).
- B3 = COUNTA(証券範囲) với 証券範囲 là named formula OFFSET(契約一覧!$A$2,0,0,COUNTA(契約一覧!$A:$A)-1,1): vùng chỉ biết khi tính (契約一覧!A2:A13). openpyxl: wb.defined_names['証券範囲'].attr_text là chuỗi OFFSET.

### C1_工事出来高請求書_第3回.xlsx (Semi-structured, mức 1, D5)

Tính năng: khối thông tin đầu (nhãn: giá trị), SUMIF tiểu kế theo 区分, dòng điều chỉnh gõ tay, tổng ≠ cộng tiểu kế (do điều chỉnh), một tổng được tham chiếu ở nhiều nơi, thuế 10%

- E19 (税抜) = E16 + E17 + E18 với E18 端数調整 là số gõ tay −3,400: cộng 2 tiểu kế (26,512,000) ≠ tổng in ra (26,508,600). Phép kiểm 'cộng tiểu kế = tổng' sẽ báo lệch; phải nhận ra dòng điều chỉnh (không có công thức) là phần giải thích.
- Cùng tổng 29,159,460 xuất hiện 3 lần: B6 (=E21, đầu trang), E21, B23 (=E21, お振込金額). Công thức cho biết đó là tham chiếu (openpyxl data_only=False); pandas / calamine chỉ thấy 3 số bằng nhau → dễ cộng đôi.
- Tiểu kế dùng SUMIF theo cột 区分: data_only / pandas / calamine trả số; quy tắc nhóm chỉ có trong công thức.
- calamine trả float, pandas(openpyxl) trả int; mọi giá trị lưu đúng với LibreOffice tính lại.

### C2s_電力料金単価表.xlsx (Structured, mức 1, D4)

Tính năng: nguồn của liên kết ngoài, 1 bảng từ A1, số 2 chữ số thập phân

- Mọi công cụ đọc được giá trị; đây là file nguồn của C2 (xl/externalLinks của C2 trỏ tới tên file này).
- C3 hiện là 32.05; cache trong C2 vẫn là 31.20 (liên kết chưa cập nhật).

### C2_電気料金請求書_2026年4月分.xlsx (Semi-structured, mức 2, D4)

Tính năng: liên kết ngoài thật (file nguồn có trong bộ, đã đổi giá), TODAY() lưu ngày cố định, ngày phụ thuộc TODAY(), tham chiếu trộn tuyệt đối / tương đối ($C2, $B2), công thức khác sheet, ROUNDDOWN, thuế 10%

- Liên kết ngoài thật tới C2s_電力料金単価表.xlsx (có trong thư mục): openpyxl trả công thức ='[1]単価'!$C3 (chỉ số [1]); tên file ở wb._external_links[0].file_link.Target. pandas / calamine trả giá trị lưu 31.2.
- File nguồn đã đổi 昼間 31.20 → 32.05 sau khi C2 được lưu: giá trị lưu (và cache trong externalLink1.xml) là 31.20; nếu cập nhật liên kết, D10 = 32.05, E10 = 58,331, 小計 = 189,771, ご請求金額 = 208,748 (ghi ở value_if_link_updated). Không công cụ nào trong 3 công cụ cập nhật liên kết. LibreOffice --convert-to cũng không mở file nguồn (kể cả khi đặt file nguồn cạnh file chính, cả tên ASCII, cả cài đặt cập nhật liên kết 'luôn luôn'): chế độ luôn tính lại dùng cache của externalLink1.xml.
- B4 = TODAY() lưu 2026/05/08, B5 = B4+30: data_only / pandas trả datetime cũ, calamine trả date; LibreOffice (cả chế độ 'không tính lại') ra ngày hôm nay và hôm nay+30. Ô B5 không có hàm volatile nhưng vẫn đổi theo ngày.
- Tham chiếu trộn ($C3, $B10) ở cột đơn giá / thành tiền: chép công thức sang cột khác sẽ giữ cột.

### C3_団体所得補償保険_見積書.xlsx (Semi-structured, mức 3, D4)

Tính năng: header 2 cấp, ô gộp, CHOOSE, named constant (=0.05), named formula, IFERROR che #DIV/0!, data validation, đoạn ghi chú gộp

- D12, D13 = CHOOSE(D10, B6, B7, B8): ô thật sự dùng phụ thuộc giá trị D10 (=2 → B7, D7, ghi ở resolved_refs).
- D15 dùng named constant 団体割引率 (refers_to '0.05'); D17 = 年払保険料 là named formula (見積書!$D$16*12): openpyxl trả '=年払保険料', phải đọc wb.defined_names để biết cách tính. pandas / calamine chỉ có số 890,568.
- D19 = IFERROR(D17/D18,"新規契約") với D18 trống: #DIV/0! bị che thành chữ; mọi công cụ trả '新規契約'.
- Bảng プラン header 2 cấp (補償内容 → 月額補償額 / 補償期間) và nhãn khối báo giá là ô gộp A:C.
- Bảo hiểm không chịu thuế tiêu dùng (ghi chú gộp A21:F23): không có dòng 消費税.

### C4_工事原価管理表_東町公民館.xlsx (Semi-structured, mức 4, D4, D5)

Tính năng: INDIRECT (tên sheet ở ô), tham chiếu vòng + tính lặp (iterate), giá trị lưu cũ (stale, calcMode=manual), shared formula, chuỗi phụ thuộc ≥3 tầng qua nhiều sheet, ô gộp, comment

- calcMode=manual + iterate=1 trong <calcPr>: openpyxl wb.calculation.calcMode='manual', iterate=True.
- 躯体工事!B5 đã sửa 120 → 132 sau lần tính cuối (comment): E5, E8, 原価管理!D6, D8, D10, D11, D13, D14, E/F tương ứng đang lưu số cũ. openpyxl data_only / pandas / calamine trả số cũ (D8 = 45,470,800); LibreOffice tính lại ra 46,610,800, 粗利率 9.3% → 7.1%. Số trên giấy và số tính lại khác nhau mà không có lỗi nào hiện ra.
- 原価管理!D5:D7 = INDIRECT("'"&B5&"'!E8"): phân tích tĩnh chỉ thấy B5; sheet nguồn ghi ở resolved_refs.
- D10 予備費 = 0.05*(D8+D10) là tham chiếu vòng: LibreOffice tính lại ra nghiệm D8/19 vì file bật tính lặp; khi thử cùng công thức trong file không bật iterate, LibreOffice ra Err:522. Phân tích phụ thuộc phải chịu được vòng (relations ghi circular).
- Cột 金額 ở 3 sheet chi tiết là shared formula (E4:E7).

### D1_部門別予算実績_2026年度上期.xlsx (Mixed, mức 1, D5)

Tính năng: quan hệ không có công thức (chỉ qua nhãn / ghi chú), dòng tổng gõ tay, tổng gõ tay lệch với cộng dòng, bảng + ghi chú trong 1 sheet, %

- Không có công thức nào: 差異, 達成率 và dòng 合計 là số dán từ hệ thống kế toán. Mọi công cụ đọc ra số; quan hệ giữa các cột chỉ có trong nhãn (合計) và ghi chú A10:A13.
- C8 (合計 実績, gõ tay) = 248,525,000 nhưng cộng C2:C7 = 248,475,000 (lệch 50,000). D8 khớp với B8 − C8 gõ tay, không khớp cộng D2:D7. Phép kiểm tất định 'cộng dòng = tổng' phải dựa vào nhãn để chạy, và phải gắn cờ chứ không tự sửa.
- 達成率 là số đã làm tròn 3 chữ số (0.966) hiển thị 96.6%: so sánh 実績 ÷ 予算 cần dung sai.

### D3_販管費_予算実績ダッシュボード_Q1.xlsx (Mixed, mức 3, D4, D5)

Tính năng: chuỗi phụ thuộc ≥3 tầng qua nhiều sheet, tham chiếu 3-D, OFFSET + COUNT (tháng mới nhất), bảng tra cứu → bảng giao dịch (VLOOKUP), SUMIFS khác sheet, một tổng được tham chiếu ở nhiều nơi, công thức trả về chữ, shared formula, đoạn văn gộp

- Chuỗi phụ thuộc 5 tầng qua 5 sheet: 仕訳明細!B (月 = MONTH(日付)&"月", 1) → tháng!D4 SUMIFS (2) → 四半期集計!C4 3-D SUM('4月:6月'!D4) (3) → 四半期集計!C8 (4) → ダッシュボード!B4 (5). Chỉ openpyxl (data_only=False) cho thấy chuỗi này; pandas / calamine thấy các số rời nhau.
- 四半期集計!C8 có 2 đường: SUM(C4:C7) theo 費目 và B11+C11+D11 theo tháng (B11:D11 là ='4月'!D8…); ダッシュボード!B3 lại tham chiếu C8. Cùng một tổng xuất hiện nhiều nơi, không được cộng thêm.
- ダッシュボード!B5, B6 = OFFSET(四半期集計!$A$10,0,COUNT(四半期集計!$B$11:$D$11)): ô thật sự dùng (D10 / D11) chỉ biết khi tính; openpyxl trả nguyên chuỗi.
- 仕訳明細!B (=MONTH(A2)&"月", chữ) và D (VLOOKUP sang 費目マスタ) là shared formula: openpyxl dịch đúng ô con (B3 → '=MONTH(A3)&"月"').
- Đoạn nhận xét gộp A8:F10 ở ダッシュボード là văn bản cho RAG.

### D4_製品原価計算ブック.xlsx (Mixed, mức 4, D4, D5)

Tính năng: mảng động FILTER / SORT (spill nhiều cột), LET, LAMBDA (LibreOffice không hỗ trợ), bảng tra cứu → bảng giao dịch (VLOOKUP), công thức tham chiếu ô trong vùng spill, data validation, quy tắc vừa ở dạng chữ vừa ở công thức

- 原価計算!A6 = FILTER(BOM!B2:C10,BOM!A2:A10=B3) spill A6:B10 (2 cột): openpyxl trả ArrayFormula(ref='A6:B10') ở A6, các ô khác trong vùng là giá trị thường; C6:C10 là VLOOKUP thường trỏ vào ô spill. Đổi B3 sang P-200 thì vùng spill đổi kích thước (4 dòng), các công thức C/D ở dòng 10 sẽ trỏ vào ô trống.
- D15 = LAMBDA(x,ROUNDUP(x*1.4,-2))(D14): xlsxwriter ghi như mảng động (cm="1"), openpyxl trả ArrayFormula(ref='D15'); giá trị lưu 24,800 đọc được ở data_only / pandas / calamine. LibreOffice 26.2 không hỗ trợ LAMBDA: ra Err:509 ở cả chế độ tính lại lẫn 'không tính lại' (công thức mảng luôn được tính khi mở).
- D13 = LET(mat,D12,rate,0.35,…): LibreOffice tính đúng; openpyxl trả chuỗi có tiền tố _xlfn.LET / _xlpm.
- F6 = SORT(部品単価!B2:C9,2,-1) spill F6:G13: là bản sắp xếp lại của bảng 部品単価, không phải dữ liệu mới; nhập cả sheet vào DB sẽ nhân đôi danh mục.
- Quy tắc tính có ở 2 dạng: chữ (sheet 計算ルール) và công thức (D12–D15); hai dạng khớp nhau.

## Trường mới trong file đáp án (.json) so với bộ chính

- `plan_days`: ngày trong kế hoạch (D4 công thức, D5 quan hệ).
- `calc`: `mode` (auto / manual: file lưu ở chế độ tính tay), `iterate` (bật tính lặp cho tham chiếu vòng).
- `names[]`: mọi tên, có `scope` (workbook hoặc tên sheet), `kind` (range / constant / formula), `depends_on`. `named_ranges[]` chỉ giữ tên cấp workbook như bộ chính.
- `external_links[]`: `target` (tên file nguồn), `sheet`, `present_in_set` (file nguồn có trong thư mục không), `cached_values` (bảng cache trong `xl/externalLinks/externalLinkN.xml`), `source_values_now` (giá trị hiện tại trong file nguồn khi khác cache).
- `shared_formulas[]`: các nhóm `<f t="shared">` (sheet, vùng, ô chủ, si).
- `cells[]` thêm: `stale` + `value_if_recalculated` / `display_if_recalculated` (giá trị lưu ≠ tính lại); `volatile` + `recalc_rule` (TODAY / NOW: kết quả tính lại phụ thuộc ngày kiểm; `value_if_recalculated` = null); `resolved_refs` (ô INDIRECT / OFFSET / CHOOSE thật sự dùng; `refs` là kết quả phân tích tĩnh); `value_if_link_updated` (nếu cập nhật liên kết ngoài từ file nguồn hiện tại); `shared_formula` (si, vai master / child; `formula` của ô con là công thức đã dịch, như Excel hiển thị và openpyxl trả); `dynamic_array.spill_range`, `spilled_from`, `formula_as_shown_in_excel` (không có tiền tố `_xlfn.`); `formula_inconsistency` (số gõ đè lên cột công thức: công thức của cột và giá trị nếu theo công thức); `libreoffice_recalc_display` (LibreOffice cho kết quả khác Excel, vd LAMBDA → Err:509).
- `relations[]`: mọi ô công thức (target ← sources, meaning, formula) với `dependency_depth` (1 = chỉ phụ thuộc hằng số; n = 1 + độ sâu lớn nhất của các ô công thức nguồn), `resolved_at_run_time`, `circular`, `external`; thêm quan hệ không có công thức (`relation_without_formula: true`, `holds`, `difference`), `subtotal_check`, `kind: reference_copy` (cùng một số được tham chiếu lại: không cộng đôi).
- `table_relations[]`: bảng tra cứu → bảng giao dịch (khoá, cột khoá, cách tra, khoá không khớp).
