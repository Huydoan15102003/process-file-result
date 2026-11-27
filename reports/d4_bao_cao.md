# Báo cáo D4: Trích xuất công thức và đối soát giá trị

> Chỗ có dòng **[KÉO ẢNH: tên_file]** là nơi dán ảnh cùng tên trong thư mục `reports/d4_images/`.

## 1. Phạm vi và phương pháp đánh giá

- Mục tiêu: Đánh giá khả năng tách ba lớp giá trị của mỗi ô công thức:
  - (1) giá trị đã lưu trong file;
  - (2) công thức gốc;
  - (3) giá trị tính lại.

  Từ đó đối soát để phát hiện các ô chưa được cập nhật hoặc bị lỗi. Kết quả của từng công cụ được đối chiếu trực tiếp với đáp án (được lưu cùng thời điểm tạo file).
- Phạm vi: 14 file `.xlsx` (độ khó 1–4), chứa tổng cộng 368 ô công thức, gồm các trường hợp:
  - tham chiếu sang sheet khác, tên định nghĩa (Named Range), INDIRECT / OFFSET, tham chiếu 3-D;
  - liên kết sang file khác, TODAY / NOW, mảng động (FILTER, SORT, UNIQUE, LET), LAMBDA;
  - công thức dùng chung, tham chiếu vòng, file lưu ở chế độ tính tay;
  - số gõ đè lên cột công thức, lỗi bị IFERROR che.

  Phần gắn cờ được kiểm tra thêm trên 10 file bẫy của Ngày 2 (có 8 ô lỗi Excel thật, đủ 7 loại) và 13 file của Ngày 3 (319 công thức, không cài số cũ hay số gõ đè).
- Công cụ thử nghiệm: Mỗi công cụ được chạy một lần duy nhất với cấu hình mặc định.
  - Phương án của Ngày 3 được giữ nguyên làm nền (các công cụ đọc đứng riêng đã bị loại ở Ngày 3):
    - ks-xlsx-parser (0.2.1, MIT): xác định ranh giới khối;
    - python-calamine (0.9.1, MIT): lấy giá trị đã lưu của từng ô;
    - openpyxl (3.1.5, MIT): lấy chữ công thức, tên định nghĩa, liên kết ngoài, trạng thái sheet, chế độ tính.
  - Ngày 4 thử nghiệm các công cụ cho bước mới là tính lại công thức:
    - LibreOffice headless (26.2, MPL-2.0): Chương trình bảng tính chạy dòng lệnh; mở file ở chế độ luôn tính lại, lưu ra `.xlsx` rồi đọc lại giá trị.
    - xlcalculator (0.5.0, MIT): Thư viện Python chuyển công thức Excel sang Python rồi tính.
    - formulas (1.3.4, EUPL 1.1+): Thư viện Python tính công thức Excel, có đọc file nguồn của liên kết ngoài.
  - Không thử nghiệm pycel (GPLv3) và HyperFormula (GPLv3 hoặc giấy phép thương mại) do giấy phép không phù hợp.

## 2. Kết luận

**Phương án đề xuất:** Giữ cách đọc của Ngày 3 làm nền: ks-xlsx-parser xác định ranh giới khối, calamine lấy giá trị đã lưu, openpyxl lấy công thức. Bổ sung LibreOffice headless để tính lại toàn bộ công thức. Cuối cùng, một bộ phép kiểm tất định so sánh giá trị đã lưu với giá trị tính lại và gắn cờ cho người kiểm. Phương án không tự sửa số và không tự chọn bên đúng. Toàn bộ được gói trong một lệnh: `.venv/bin/python -m ingest.formula_layers file.xlsx --blocks`.

**Tại sao cần kết hợp?** Cách đọc của Ngày 3 chỉ đọc file, không tính lại.
- File lưu ở chế độ tính tay có thể chứa giá trị cũ. Ví dụ ở file C4, ô `原価管理!D6` chứa công thức `=INDIRECT("'"&B6&"'!E8")`:
  - giá trị lưu trong file là 27.757.000;
  - tính lại ra 28.897.000, vì số lượng ở sheet 躯体工事 đã được sửa mà file chưa tính lại.
- Cách đọc của Ngày 3 trả 27.757.000. Ô tổng `D8` cũng sai theo (lưu 45.470.800, đúng là 46.610.800). Cả 16 ô cũ trong bộ dữ liệu đều bị trả nguyên mà không có dấu hiệu nào.
- Ngược lại, LibreOffice tính lại đúng nhưng chỉ cho giá trị sau khi tính, không cho biết giá trị nào trong file đã cũ.

Việc kết hợp giữ được đồng thời ba lớp giá trị. Chỗ hai bên lệch nhau chính là chỗ cần người kiểm.

- Khả năng tách ba lớp: phương án kết hợp đáp ứng đầy đủ; LibreOffice đáp ứng lớp tính lại; cách đọc của Ngày 3 đáp ứng lớp giá trị đã lưu và công thức; formulas đáp ứng một phần lớp tính lại; xlcalculator không đáp ứng.
- Độ chính xác dữ liệu:
  - giá trị đã lưu 367/368 ô (ô còn lại chỉ khác cách ghi ngày giờ);
  - công thức gốc 368/368 ô (kể cả ô con của công thức dùng chung);
  - giá trị tính lại khớp đáp án 362/363 ô (ô còn lại là LAMBDA).
- Đối soát: các cờ trúng 63/63 ô đáp án đánh dấu, gồm 16/16 ô giá trị cũ. Có 6 cờ thừa.
- Tốc độ xử lý trung bình: 0,8 giây/file cho phần đối soát; 1,1 giây/file khi có chia khối (`--blocks`).
- Hạn chế:
  - Với liên kết sang file khác, phương án biết ô nào có liên kết và tên file nguồn, nhưng không biết file nguồn đã thay đổi hay chưa.
  - LibreOffice không tính được LAMBDA.
  - Bảng nhỏ một sheet bị ks-xlsx-parser gộp cả dòng tiêu đề và dòng tổng vào khối.

## 3. Xếp hạng công cụ

| Hạng | Công cụ | Khả năng tách ba lớp | Ưu điểm | Hạn chế |
|---|---|---|---|---|
| 1 | Phương án kết hợp (calamine + openpyxl + LibreOffice + ks-xlsx-parser + phép kiểm) | Đáp ứng | Đủ ba lớp; cờ trúng 63/63; mỗi công thức kèm danh sách ô nguồn và khối chứa nó; 0,8–1,1 s mỗi file | 6 cờ thừa; không biết file nguồn của liên kết ngoài đã đổi |
| 2 | LibreOffice headless | Đáp ứng lớp tính lại | Khớp 362/363 ô; đúng mọi loại công thức trừ LAMBDA, kể cả INDIRECT, OFFSET, 3-D, mảng động, tham chiếu vòng; 0,8 s mỗi file | Không tự trả giá trị đã lưu; không mở file nguồn của liên kết ngoài; mã lỗi đôi khi khác Excel |
| 3 | ks-xlsx-parser + calamine + openpyxl (cách của Ngày 3) | Đáp ứng lớp giá trị đã lưu và công thức | Công thức 368/368 nằm trong khối; giá trị đã lưu 367/368; không ô nào ngoài khối | Không tính lại: trả giá trị cũ ở cả 16 ô |
| 4 | formulas | Đáp ứng một phần lớp tính lại | Khớp 188/221 ô; đọc được file nguồn của liên kết ngoài | Không đọc được tham chiếu 3-D (2 file lỗi toàn bộ); COUNTA trên tên dùng OFFSET ra 1 thay vì 12; SORT trả trống; sai mà không báo |
| 5 | xlcalculator | Không đáp ứng | Phép tính cơ bản trong cùng sheet (file B1 khớp 40/40) | Khớp 121/353 ô; VLOOKUP 15/63, INDIRECT 0/5; liên kết ngoài trả 0 mà không báo; hết bộ nhớ ở file B4 |

**Độ chính xác của bước tính lại theo loại công thức** (số ô khớp / số ô có đáp án; formulas và xlcalculator chỉ tính trên các file chạy được; một ô có thể thuộc nhiều loại):

| Loại công thức | Số ô | LibreOffice | xlcalculator | formulas |
|---|---|---|---|---|
| Công thức thường trong cùng sheet | 205 | 205/205 | 87/205 | 130/147 |
| Tham chiếu sheet khác | 102 | 102/102 | 19/93 | 49/52 |
| Tên định nghĩa | 27 | 27/27 | 15/26 | 8/9 |
| INDIRECT / OFFSET | 7 | 7/7 | 0/7 | 0/3 |
| Tham chiếu 3-D | 14 | 14/14 | 0/14 | lỗi cả file |
| Mảng động, LET | 7 | 7/7 | 0/3 | 4/7 |
| LAMBDA | 1 | 0/1 | 0/1 | 0/1 |
| Liên kết ngoài (theo giá trị lưu trong file) | 11 | 11/11 | 0/11 | 4/11 |
| Tham chiếu vòng | 1 | 1/1 | 0/1 | 0/1 |
| **Tổng** | **363** | **362/363** | **121/353** | **188/221** |

## 4. Lỗi ghi nhận: giá trị đã lưu không còn đúng

**Lỗi chính: giá trị cũ không được công cụ chỉ đọc phát hiện.** Cách đọc của Ngày 3 (ks-xlsx-parser + calamine + openpyxl) chỉ đọc file nên trả nguyên giá trị đã lưu, kể cả khi giá trị đó không còn khớp với công thức.

- Trường hợp file lưu ở chế độ tính tay:
  - File C4 (bảng quản lý giá thành công trình): số lượng ở sheet 躯体工事 được sửa nhưng file chưa tính lại. 12 ô lưu giá trị cũ, từ `躯体工事!E5` lan qua tổng sheet (`E8`), ô INDIRECT `原価管理!D6`, tổng `D8` đến các ô 予備費, 粗利, 粗利率. Riêng `D10 = 0.05*(D8+D10)` còn là tham chiếu vòng.
  - File B4 (sổ hợp đồng bảo hiểm): phí của một hợp đồng được sửa nên 4 ô tổng hợp lưu giá trị cũ. Một trong số đó (`集計!I12`) không có công thức: nó nằm trong vùng tràn của công thức mảng `SORT` ở `I8`, nên chỉ phát hiện được khi so cả các ô không có công thức trước và sau khi tính lại.
- Trường hợp kết quả phụ thuộc ngày chạy:
  - File A2: `B3 = IF(TODAY()>=改定日, …)` lưu 「2025年度料金」, tính lại vào ngày đo ra 「2026年4月改定料金」. File không sai.
  - Phương án tách riêng 5 ô loại này, kể cả ô phụ thuộc gián tiếp như C2 `B5 = B4+30`, và không coi là giá trị cũ.
- Trường hợp liên kết sang file khác:
  - File C2: đơn giá `D10 = '[1]単価'!$C3` lưu 31,2. File nguồn hiện ghi 32,05.
  - LibreOffice dùng bản sao giá trị của file nguồn lưu sẵn trong file nên vẫn ra 31,2.
  - xlcalculator trả 0 mà không báo (A2 `D18`: 0, đáp án 60.500).
- Trường hợp lỗi bị che: A1 `C14 = IFERROR(…VLOOKUP…, "要確認")`.
  - Bên dưới là `#N/A` nhưng ô chỉ hiện chữ 「要確認」.
  - Ô bên cạnh `D14 = C14>500000` ra `TRUE` vì chữ luôn lớn hơn số khi so sánh.
- Trường hợp số gõ đè: B2 `給与計算!G8` là số 70.000 nằm giữa cột công thức `=ROUND(D/160*1.25*F,0)`, trong khi theo công thức phải là 71.484.
- Trường hợp phần mềm khác không mở được: mở bằng Google Sheets, file C4 hiện `#REF!` ở `D10` (tham chiếu vòng) và 3 ô phụ thuộc; file D3 hiện `#REF!` ở 四半期集計 dòng 4–8 (tham chiếu 3-D). Excel và LibreOffice tính đúng hai file này.
- **Nguyên nhân cốt lõi:** Mỗi ô công thức trong Excel lưu cả biểu thức lẫn kết quả của lần tính cuối. Kết quả này không còn đúng khi file ở chế độ tính tay, khi file nguồn của liên kết thay đổi, hoặc khi công thức phụ thuộc ngày. Công cụ chỉ đọc lấy kết quả đã lưu, nên không thể biết kết quả đó cũ.
- **Hướng xử lý khuyến nghị:**
  - Tính lại bằng LibreOffice rồi so với giá trị đã lưu. Chỗ lệch được gắn cờ cho người kiểm, không tự sửa số.
  - Các trường hợp có nguyên nhân khác được gắn cờ riêng: ô theo ngày, liên kết ngoài, tham chiếu vòng, LAMBDA, số gõ đè, lỗi bị che.
  - Không viết quy tắc riêng cho từng bố cục hay từng file.
- **Cờ thừa của phương án (6 ô):**
  - C2 `請求書!B9`: số đầu cột, ngay trên hai công thức chép xuống, bị gắn cờ số gõ đè.
  - D4 `原価計算!D15`: LibreOffice ra `#VALUE!` với LAMBDA nên ô bị gắn thêm cờ ô lỗi (đã có cờ "LibreOffice không tính được").
  - File bẫy B7 của Ngày 2, `エラー!B4` và `B6`: LibreOffice ghi mã lỗi khác Excel (`#REF!` thành `#NAME?`, `#NUM!` thành `#VALUE!`) nên bị gắn cờ giá trị cũ.
  - File D3 của Ngày 3, `ピボット!A8` và `E4`: LibreOffice làm mới bảng pivot và ghi nhãn tổng theo ngôn ngữ của nó (総計 thành Total Result).

**Hình ảnh minh họa** (mỗi trường hợp gồm ảnh file Excel gốc và đầu ra cuối của phương án kết hợp, có khối, công thức, định dạng số và cờ):

File C4: file lưu ở chế độ tính tay; các ô giá trị cũ được gắn cờ kèm giá trị tính lại; ô INDIRECT và ô tham chiếu vòng có cờ riêng.
File Excel gốc (sheet 原価管理):
**[KÉO ẢNH: 01_D4_C4_file_goc.png]**
Đầu ra sau khi kết hợp calamine, openpyxl, LibreOffice và ks-xlsx-parser (có khối, công thức, định dạng số và cờ):
**[KÉO ẢNH: 02_D4_C4_dau_ra.png]**

File B2: số gõ đè G8 được gắn cờ kèm công thức đúng của cột; dòng E099 không có trong bảng tra, ba ô VLOOKUP bị IFERROR đổi thành 「未登録」 và 0.
File Excel gốc (sheet 給与計算):
**[KÉO ẢNH: 03_D4_B2_file_goc.png]**
Đầu ra sau khi kết hợp calamine, openpyxl, LibreOffice và ks-xlsx-parser:
**[KÉO ẢNH: 04_D4_B2_dau_ra.png]**

File C2: đơn giá lấy từ file khác (cờ liên kết ngoài); ngày phát hành dùng TODAY và hạn thanh toán phụ thuộc vào ô đó (cờ theo ngày); ô B9 là cờ thừa số gõ đè.
File Excel gốc (sheet 請求書):
**[KÉO ẢNH: 05_D4_C2_file_goc.png]**
Đầu ra sau khi kết hợp calamine, openpyxl, LibreOffice và ks-xlsx-parser:
**[KÉO ẢNH: 06_D4_C2_dau_ra.png]**

**Các trường hợp xử lý chính xác:**
- File D3 (sheet 四半期集計): các ô `SUM('4月:6月'!C4)` cộng cùng một ô qua ba sheet. LibreOffice tính đúng 14/14 ô tham chiếu 3-D; danh sách ô nguồn ghi đủ ba ô `4月!C4`, `5月!C4`, `6月!C4`; không có cờ.
- File B1: công thức dùng chung (chỉ ô đầu cột lưu biểu thức, các ô bên dưới chỉ trỏ về ô đầu). Phương án trả đủ 40/40 công thức, ô bên dưới được dịch đúng theo dòng.
- File C4 (sheet 原価管理): ô INDIRECT lấy tên sheet từ chữ trong ô. LibreOffice tính đúng 7/7 ô INDIRECT / OFFSET của bộ dữ liệu.

File D3: tham chiếu 3-D được tính đúng, không có cờ.
File Excel gốc (sheet 四半期集計):
**[KÉO ẢNH: 07_D4_D3_file_goc.png]**
Đầu ra sau khi kết hợp calamine, openpyxl, LibreOffice và ks-xlsx-parser:
**[KÉO ẢNH: 08_D4_D3_dau_ra.png]**

## 5. Ghi chú về phương pháp đo

- Bộ dữ liệu: Gồm 14 file `.xlsx` với 368 ô công thức. Đáp án chuẩn được tạo đồng thời với thời điểm chuẩn bị dữ liệu. Phần gắn cờ được đo thêm trên 10 file bẫy của Ngày 2 và 13 file của Ngày 3.
- Điều kiện đo: Các công cụ chạy một lần duy nhất với tham số mặc định, ngoại trừ:
  - LibreOffice đặt chế độ luôn tính lại khi mở;
  - calamine đặt `skip_empty_area=False` để giữ đúng tọa độ ô.

  Phần đối soát được chạy lại lần hai để kiểm tra; kết quả giống hệt lần đầu.
- Tiêu chí "khớp": Một ô khớp khi giá trị số (sai lệch tương đối dưới 10⁻⁹) hoặc chữ bằng giá trị trong đáp án sau khi tính lại.
  - 5 ô TODAY / NOW không có đáp án cố định nên không tính vào số khớp.
  - Ô liên kết ngoài được chấm theo giá trị lưu trong file.
- Tiêu chí cờ: Mỗi loại cờ được so với danh sách ô đáp án đánh dấu, tính số ô trúng, sót và thừa, kèm địa chỉ từng ô.
- Hiệu chỉnh thang chấm: Lần chấm cờ đầu tiên sai ba chỗ:
  1. Ghi chú "bị IFERROR che" của A1 `C14` không được nhận là lỗi bị che.
  2. Cột `=IFERROR(B2,0)` bọc các ô lỗi của file bẫy B7 chưa được tính là lỗi bị che, vì đáp án chỉ mô tả cột này bằng lời.
  3. CHOOSE bị tính vào nhóm INDIRECT / OFFSET, dù mọi ô nguồn của CHOOSE đã viết trong công thức.

  Sau khi sửa thang chấm, phép kiểm không thay đổi.
- Bổ sung phép kiểm: Lần đo đầu chỉ xét ô có công thức, nên sót ô giá trị cũ `B4 集計!I12` thuộc vùng tràn của mảng động; thang chấm lúc đó cũng bỏ qua ô này. Phép kiểm được bổ sung theo nguyên tắc chung: ô không có công thức mà giá trị thay đổi khi tính lại là ô do công thức khác tạo ra. Sau bổ sung, số ô giá trị cũ phát hiện được là 16/16, đồng thời phát sinh 2 cờ thừa ở nhãn bảng pivot của Ngày 3.
- Kết quả mở bằng Google Sheets được ghi nhận từ ảnh chụp màn hình khi mở file trên Google Sheets.

## 5b. Phương án kết hợp

- Phân chia vai trò:
  - python-calamine trích xuất giá trị đã lưu của từng ô;
  - openpyxl cung cấp công thức, tên định nghĩa, liên kết ngoài, chế độ tính, trạng thái sheet và giá trị lỗi (calamine trả rỗng ở ô lỗi);
  - LibreOffice tính lại toàn bộ công thức;
  - ks-xlsx-parser xác định ranh giới khối (tùy chọn `--blocks`).
- Quy trình ghép dữ liệu:
  1. Bốn công cụ chạy độc lập trên cùng một file.
  2. Kết quả được ghép theo tọa độ ô (`sheet!ô`).
  3. Phép kiểm tất định so giá trị đã lưu với giá trị tính lại, và đọc công thức để biết loại công thức (TODAY / NOW, liên kết ngoài, INDIRECT, IFERROR, tham chiếu vòng qua danh sách ô nguồn).

  Mã ghép và phép kiểm được viết riêng (`ingest/formula_layers.py`). Mã không thay đổi giá trị của bất kỳ công cụ nào và không chọn bên đúng.
- Đầu ra cho mỗi ô công thức: giá trị đã lưu, công thức, giá trị tính lại, danh sách cờ, danh sách ô nguồn, khối chứa ô và các ô nguồn nằm ngoài khối. Ví dụ:

  ```json
  {"sheet": "原価管理", "cell": "D6", "formula": "=INDIRECT(\"'\"&B6&\"'!E8\")",
   "saved": 27757000, "recalculated": 28897000, "flags": ["indirect", "stale"],
   "reads": ["原価管理!B6"], "block": "原価管理!A4:F8", "reads_outside_block": []}
  ```

  Kèm theo là cờ của cả file (tính tay, tính lặp, danh sách file liên kết ngoài, sheet ẩn), các ô vùng tràn có giá trị cũ, và các ô số gõ đè kèm công thức của cột.
- Kết quả thực nghiệm trên 14 file:
  - cờ giá trị cũ 16/16, theo ngày 5/5, liên kết ngoài 11/11, tham chiếu vòng 1/1, INDIRECT / OFFSET 8/8, LibreOffice không tính được 1/1, lỗi bị IFERROR che 5/5, số gõ đè 1/1;
  - trên bộ bẫy Ngày 2: ô lỗi 8/8, lỗi bị IFERROR che 7/7;
  - 368/368 ô công thức có khối; 147 công thức đọc ô nằm ngoài khối của chính nó (không tính liên kết ngoài và đích của INDIRECT, đã có cờ riêng).
- Kiểm tra hồi quy: Các phiên bản đã đo được ghim trong `requirements-excel.txt`. Sau mỗi lần nâng phiên bản, chạy `.venv/bin/python -m bench.eval_d4_flags --check` để so với mốc `bench/baselines/d4_flags.json`. Lệnh báo lỗi nếu có ô trúng, sót hoặc thừa thay đổi.
- Xem dữ liệu kết quả: Có thể tham khảo trực tiếp tại trang `/days`, mục D4, phần "Chi tiết kỹ thuật": chọn tab "Output cuối (4 công cụ)" hoặc "Cờ đối soát (đề xuất)", rồi nhấn nút "JSON thô".

## 5c. Tài nguyên và cấu hình chạy

Yêu cầu phần cứng: Không dùng GPU, LLM hay OCR. Toàn bộ công cụ đọc, tính lại và phân tích file `.xlsx` hoàn toàn bằng CPU.

| Cách đọc | Thời gian mỗi file (14 file) |
|---|---|
| xlcalculator (tính lại) | 0,49 s (trung bình) |
| formulas (tính lại) | 0,49 s (trung bình) |
| LibreOffice headless (tính lại) | 0,81 s (trung bình) |
| Phương án kết hợp, không chia khối | 0,8 s (trung bình) |
| Phương án kết hợp, có `--blocks` | 1,1 s (trung bình) |

Thời gian của từng công cụ tính lại đo bên trong tiến trình, không gồm khởi động Python. Thời gian của phương án kết hợp là tổng thời gian chạy 14 file chia đều.

Bộ nhớ và thời gian của từng thành phần trong phương án kết hợp, theo kích thước file (gồm khởi động tiến trình; bộ nhớ là mức cao nhất của tiến trình):

| File | python-calamine | openpyxl | LibreOffice | ks-xlsx-parser |
|---|---|---|---|---|
| 12 KB, 4 sheet | 0,15 s · 50 MB | 0,16 s · 48 MB | 0,97 s · 311 MB | 0,41 s · 62 MB |
| 44 KB, báo giá dạng ô lưới | 0,16 s · 50 MB | 0,55 s · 55 MB | 1,11 s · 310 MB | 0,97 s · 85 MB |
| 2,9 MB, 50.000 dòng | 0,48 s · 107 MB | 4,9 s · 521 MB | 3,6 s · 396 MB | 20,2 s · 2,2 GB |

Cấu hình máy kiểm tra: Intel Core i5-14400F (16 luồng), 30 GB RAM, OS Linux 7.0, môi trường Python 3.14.4.

Phiên bản công cụ: python-calamine 0.9.1 (MIT), openpyxl 3.1.5 (MIT), LibreOffice 26.2 (MPL-2.0), ks-xlsx-parser 0.2.1 (MIT), xlcalculator 0.5.0 (MIT), formulas 1.3.4 (EUPL 1.1+).

Cấu hình chi tiết:
- calamine sử dụng `to_python(skip_empty_area=False)` (để duy trì tọa độ ô).
- openpyxl đọc hai lần: `data_only=False` lấy công thức, `data_only=True` lấy giá trị và ô lỗi.
- LibreOffice chạy `--headless --convert-to xlsx` với `OOXMLRecalcMode=0` (luôn tính lại), mỗi lần chạy dùng một hồ sơ người dùng tạm riêng; kết quả đọc lại bằng calamine và openpyxl.
- ks-xlsx-parser dùng `parse_workbook(path)` trong tiến trình riêng.
- xlcalculator dùng `ModelCompiler().read_and_parse_archive(path)` và `Evaluator.evaluate` cho từng ô công thức.
- formulas dùng `ExcelModel().loads(path).finish().calculate()`.

Tất cả đều không áp dụng thêm tiền/hậu xử lý ngoài phần ghép và phép kiểm của phương án kết hợp.
