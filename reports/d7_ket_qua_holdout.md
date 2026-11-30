# D7: kết quả OCR trên bộ scan mới (26 trang, HunyuanOCR và OvisOCR3)

Chấm theo `reports/d7_rubric.md`, code chấm khoá ở commit 2badea3 (danh sách trang thêm ở 38f0458, e95b2a9). Mỗi model chạy 1 lần; LLM không xác định nên chênh lệch vài ô giữa hai model không đủ để kết luận. Script chấm: `out/d7h/score_holdout.py`, kết quả: `out/d7h/scores.json`.

## Đã chấm gì

- 12 file, 26 trang của `data/holdout_excel/scan/` (`bench/d7_holdout_pages.txt`). Không trang nào bị cắt (mọi lần gọi model dừng ở `stop`).
- **Quy tắc sheet rộng hơn khổ giấy** (`cut_by_columns`, như D6) loại **9/12 file, 20/26 trang**: A1, A5, B1, C1, C2, C5, D3, D4, D5. Các file này xuất PDF không co trang, nên một dòng Excel bị in sang 2 trang (vd. cột "回答" của FAQ ở trang 2, cột ngày ở trang 3; bảng giá: 5 cột đầu ở trang 1, các cột còn lại ở trang 2).
- **Bảng chính còn 6 trang của 3 file**: B3 (trang 1, 2), C3 (trang 1), C4 (trang 1, 2, 3). Không có trang nhóm A và D, chỉ một file nhóm B. 20 trang bị loại được chấm bằng cùng code và ghi riêng ở cuối, chỉ để tham khảo.
- **Dạng đáp án**: `expected_pdf/<file>.pdf.json` chỉ có `must_appear[]` = {sheet, addr, text}; không có `type`, `table_id`, `pages`. Đã chuyển như sau, không đổi chỉ số nào:
  - `text`: lấy nguyên `must_appear.text` (đáp án đã kiểm từng chữ có trong lớp chữ PDF gốc).
  - `type`: kiểu ô trong đáp án workbook (`expected/<file>.json`). 11 ô in ra của sheet 見積_外壁 (C4) là công thức không lưu kết quả (`empty-cached`); đáp án ghi `type_if_recalculated = number` và PDF in giá trị tính lại, nên lấy `number`.
  - `table_id`: thứ tự của bảng trong `tables[]` của đáp án workbook có vùng chứa ô (bảng ở bộ mới không có `id`).
  - `pages`: đo như đáp án của bộ dùng để viết bộ chấm (`bench.make_excel_fake_pdf.find_text`: pdftotext raw / default / layout trên PDF gốc `data/holdout_excel/pdf/<file>.pdf`). Trang scan N là trang N của PDF gốc (`gen/pdfs.py` render lần lượt từng trang).
  - Mục không phải ô (text box, header / footer) không chấm, như trước. 1 ô của D4 (`#REF!`, LibreOffice in `#NAME?`) không có trong PDF nên không gán trang.
  - Mọi chỉ số đều chấm được sau khi chuyển.

## Bảng 1: tổng (6 trang chính)

| Model | Trang | Trang bị cắt | Giây/trang | Chữ | Số ≥3 chữ số | Ô bảng khớp | Bảng tìm thấy | Gộp / tách | Hàng bảng | Cột bảng |
|---|---|---|---|---|---|---|---|---|---|---|
| HunyuanOCR | 6 | 0 | 20,5 | 346/440 | 155/229 | 113/228 | 5/8 | 0 / 0 | 211/211 | 447/459 |
| OvisOCR3 | 6 | 0 | 29,8 | 425/440 | 228/229 | 217/228 | 7/8 | 0 / 0 | 440/440 | 747/790 |

Thời gian trung bình trên cả 26 trang: HunyuanOCR 14,8 giây/trang, OvisOCR3 17,6 giây/trang.

## Bảng 2: lỗi ký tự (6 trang chính)

Chữ ở bảng này chỉ tính ô từ 2 ký tự (`analyse_page`), nên mẫu số khác bảng 1.

| Model | Số đúng | Số: định dạng / nhầm chữ số / thiếu-thừa chữ số / không đọc | Chữ đúng | Chữ: chữ Trung giản thể / nhầm Hán / nhầm ký tự khác / đọc một phần / không đọc | Cặp chữ số nhầm |
|---|---|---|---|---|---|
| HunyuanOCR | 155/229 | 0 / 6 / 3 / 65 | 285/369 | 0 / 0 / 0 / 13 / 71 | 8→0 ×6 |
| OvisOCR3 | 228/229 | 0 / 0 / 0 / 1 | 354/369 | 0 / 1 / 1 / 2 / 11 | – |

9 lỗi "nhầm chữ số / thiếu-thừa chữ số" của HunyuanOCR đều ở C3 và thực chất là số không đọc ra. Model bỏ cả cột số tiền, rồi bộ phân loại ghép số cần tìm với số khác trên trang: "800" ghép với "000" của mã bưu chính / số điện thoại, nên ra cặp 8→0; "▲3,000" ghép với "000"; "380" ghép với "30" của ngày. Lỗi số duy nhất của OvisOCR3 là một ô đáp án không in ở trang đó (xem mục "Vấn đề của bộ chấm").

## Bảng 3: cấu trúc bảng và phép kiểm (6 trang chính)

| Model | Bảng HTML | Thẻ `<img>` | Bảng kiểm được | Dòng kiểm SL×ĐG | Dòng tổng | Dòng có số đọc sai | Bắt bởi SL×ĐG | Bắt bởi dòng tổng | Không bắt | Báo nhầm |
|---|---|---|---|---|---|---|---|---|---|---|
| HunyuanOCR | 0 | 0 | 3 | 6 | 6 | 5 | 0 | 0 | 5 | 0 |
| OvisOCR3 | 15 | 0 | 10 | 32 | 14 | 0 | 0 | 0 | 0 | 2 |

5 "dòng có số đọc sai" của HunyuanOCR (C4 trang 2, 3) đều do bộ chấm. Model ghi số lượng và đơn vị chung một ô ("6.5㎡", "182 m²"), và chữ "2" của ㎡ / m² bị tính là chữ số ("6.5㎡" thành "652"). Số lượng đọc đúng. Trên 6 trang này không có dòng bảng nào thật sự có số đọc sai, nên phép kiểm không có gì để bắt. 2 lần báo nhầm của OvisOCR3 đều ở bảng thuế theo thuế suất của C3 ("10%対象 小計", "合計（税込）"): bảng đọc đúng, nhưng dòng tổng của bảng này không phải tổng các dòng phía trên. 18 dòng hàng của C3 đều qua phép SL×ĐG.

## Theo nhóm file (6 trang chính): chữ · số ≥3 chữ số

| Nhóm | Trang | HunyuanOCR | OvisOCR3 |
|---|---|---|---|
| A văn bản | 0 | – | – |
| B danh sách (B3) | 2 | 69/101 · 80/115 | 100/101 · 115/115 |
| C hoá đơn / báo giá / đơn hàng (C3, C4) | 4 | 277/339 · 75/114 | 325/339 · 113/114 |
| D hỗn hợp | 0 | – | – |

## Ví dụ lỗi chính

**HunyuanOCR**: lỗi chính là bỏ một phần trang. Model vẫn dừng bình thường (`stop`), không phải do hết token.
1. B3 trang 1: chỉ ghi bảng đầu (合板・ボード類). Bỏ tiêu đề "建材価格表　2025年10月改定版", dòng "みずなら建材株式会社 営業部…", cả khối "■ 断熱材" (IN-GW50 グラスウール 16K … 4,680 / 5,148 / 3,650 / 4,015) và chú thích: 30 chữ, 35 số không đọc.
2. C3: ghi tên hàng nhưng bỏ các cột 日付, 伝票No, 数量, 単位, 単価, 金額, 税率. Các số 2,380 / 14,280 / 1,980 / 7,920 … không đọc; không ra bảng nào.
3. C3: thêm câu tiếng Trung không có trên trang ở đầu bài: "以下是整理好的文字信息。".
4. C4 trang 2: bỏ khối tổng "小計 1,062,900 / 消費税(10%) 106,290 / 合計".
5. C4 trang 3: bỏ dòng "有効期限：見積日より30日".
6. C4 trang 1, 3: khối hai cột ở đầu trang bị đọc xen dòng: "件名：外壁塗装工事（第2期） 株式会社すみれ住設 工事場所：月見野町4-2 TEL … 若葉台市中央4-1-7". Ô người gửi "株式会社 すみれ住設 / 若葉台市中央4-1-7 / TEL … / 担当：…" chỉ đọc được một phần.
7. C4 trang 1: "1.5 ㎥" đọc thành "1.5 ㎡".
8. B3 trang 2: "10%" và "税込価格は1円未満切捨て" (hai ô) gộp vào một ô bảng.

**OvisOCR3**:
1. B3 trang 1: "ロックウール" → "ロッタウール" (ク→タ).
2. C3: "使い捨て容器 丼用 50個" → "使い捨て容器并用50個" (丼→并).
3. C4 trang 2, 3: đơn vị "㎡" ghi thành LaTeX "$m^{2}$" nên không khớp (10 ô).
4. C4 trang 1: "㎥" ghi thành "$m^{{2}}$": vừa là LaTeX, vừa sai số mũ.
5. B3 trang 2: bảng 2 cột "設定値" ghi thành chữ thường, theo cột chứ không theo hàng (tên mục rồi mới đến giá trị), nên 0/5 ô bảng.
6. C4 trang 1, 3: khối "備考" nhiều dòng chỉ đọc được một phần liền mạch.

**Phép kiểm**:
- Bắt được: 0 trên cả 26 trang, vì không có dòng bảng nào thật sự có số đọc sai.
- Báo nhầm, OvisOCR3, C3: "10%対象 小計 | 45,860" và "合計（税込） | 200,868". Bảng thuế theo thuế suất đọc đúng; phép cộng dòng lấy các dòng phía trên làm phần cộng.
- Báo nhầm, cả hai model, D4 trang 1 (trang bị loại): "総額（税込） | 911,900 | 1,403,600 | (491,700)". Bảng tổng hợp chi phí luỹ kế đọc đúng.
- Báo nhầm, HunyuanOCR, D4 trang 1 (trang bị loại): SL×ĐG trên dòng "人工 | 8 | 4 | 2 | 1".

## Vấn đề của bộ chấm (ghi lại, không sửa chỉ số)

1. **Quy tắc sheet rộng loại 20/26 trang.** Bảng chính chỉ còn 6 trang của 3 file, không có nhóm A, D. Các trang bị loại vẫn chấm được: số trang được đo từ lớp chữ PDF gốc nên ô vẫn gán đúng trang, trừ trường hợp ở mục 2.
2. **Gán trang theo chuỗi con trên chữ đã bỏ khoảng trắng.** Một số được gán vào trang chỉ có nó như một phần của số khác, hoặc của hai ô liền nhau. Ví dụ ô "200" (C2, trang 1) được gán thêm trang 2 vì "76,000 2025/10/24" thành "…0002025…". Trên trang đó, số này luôn bị tính "không đọc", có khi "nhầm chữ số" (200→000 ghép với "000-123-4567").
   - 6 trang chính: 1 ô ("3,200" của 見積_外壁, gán vào C4 trang 2). Đây là lỗi số duy nhất của OvisOCR3.
   - 20 trang bị loại: 32 ô (C5 trang 1: 16 ô "8,000", "900" của các sheet báo giá khác). Đó là toàn bộ 32 số "sai" của OvisOCR3, và 32 trong 56 số "sai" của HunyuanOCR trên các trang này.
3. **Nhiều sheet cùng mẫu** (C4: 3 báo giá, mỗi trang một sheet): ô có chữ trùng (tiêu đề cột, "小計", "㎡", khối người gửi, "有効期限…") được tính trên mọi trang in chữ đó, mỗi sheet một lần. Khoảng 115/148 ô đáp án mỗi trang C4 thuộc loại này, nên một chữ bỏ sót bị tính 3 lần (vd. HunyuanOCR C4 trang 2: 9 chữ "không đọc" = 小計 / 消費税(10%) / 合計 × 3 sheet).
4. **Phân loại lỗi số** ghép số không đọc ra với bất kỳ số nào khác trên trang (mã bưu chính, số điện thoại, ngày), nên "không đọc" có thể thành "nhầm chữ số" (Bảng 2).
5. **Dòng có số sai** tính chữ "2" của ㎡ / m² là chữ số khi số lượng và đơn vị chung một ô (Bảng 3).

## 20 trang bị loại (cùng code chấm, chỉ để tham khảo)

| Model | Trang | Giây/trang | Chữ | Số ≥3 chữ số | Ô bảng khớp | Bảng tìm thấy | Gộp / tách | Lỗi số: nhầm / thiếu-thừa / không đọc | Lỗi chữ: Trung / Hán / ký tự khác / một phần / không đọc | Bảng HTML / `<img>` | Dòng số sai / báo nhầm |
|---|---|---|---|---|---|---|---|---|---|---|---|
| HunyuanOCR | 20 | 13,1 | 1105/1133 | 261/317 | 365/370 | 18/18 | 1 / 0 | 2 / 0 / 54 | 0 / 0 / 3 / 20 / 5 | 0 / 0 | 0 / 2 |
| OvisOCR3 | 20 | 14,0 | 1117/1133 | 285/317 | 367/370 | 18/18 | 0 / 0 | 2 / 0 / 30 | 0 / 0 / 0 / 15 / 1 | 10 / 1 | 0 / 1 |

Trong 317 số, 32 ô không in như một số riêng trên trang được gán (mục 2 ở trên). Trừ 32 ô đó, OvisOCR3 không sai số nào. HunyuanOCR sai thêm 24 số, đều ở C5 trang 2: trang chỉ có một cột 13 số, model chỉ ghi "総合計 | 1,268,982" và bỏ 12 số còn lại. Mỗi số tính hai lần: một lần cho ô của sheet 集計, một lần cho ô tổng cùng giá trị ở sheet báo giá tương ứng (in ở trang khác, nhưng chữ trùng nên cũng được gán vào trang này).

Theo nhóm (chữ · số): A (A1, A5, 3 trang): HunyuanOCR 69/70 · –, OvisOCR3 69/70 · –. B (B1, 2 trang): 295/298 · –, 298/298 · –. C (C1, C2, C5, 8 trang): 438/453 · 127/178, 439/453 · 151/178. D (D3, D4, D5, 7 trang): 303/312 · 134/139, 311/312 · 134/139.

Ví dụ: HunyuanOCR "LEDヘッドランプバルブ H4" → "LEDヘッドランプパルブH4" (バ→パ, B1); HunyuanOCR bỏ tiêu đề "Wholesale Price List" và dòng "Prices in JPY excluding consumption tax…" (D5); OvisOCR3 có 1 thẻ `<img>` ở D4 trang 2.
