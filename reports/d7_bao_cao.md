# Báo cáo D7: Đọc PDF scan

> Chỗ có dòng **[KÉO ẢNH: tên_file]** là nơi dán ảnh cùng tên trong thư mục `reports/d7_images/`.

Ngày 7 đo việc đọc bản scan (báo giá, hoá đơn, bảng giá) bằng OCR, đặt model vào đúng chỗ đọc ảnh trong luồng của LocalAI.

**Kết quả:** chọn OvisOCR3. Trên 6 trang bảng chính, OvisOCR3 đọc đúng 228/229 số và 217/228 ô bảng; HunyuanOCR (model LocalAI đang dùng) đúng 155/229 số và 113/228 ô bảng.

**Còn yếu:** HunyuanOCR bỏ cả phần trang (bảng thứ hai, cột số tiền, khối tổng) mà không báo lỗi; OvisOCR3 còn nhầm vài chữ và ghi đơn vị ㎡ thành công thức.

## 1. Phạm vi và phương pháp đánh giá

- Mục tiêu: so chữ model đọc ra trên từng trang scan với đáp án:
  1. Chữ và số có đủ, đúng từng ký tự không?
  2. Bảng có ra thành bảng không, ô có đúng hàng, đúng cột không?
  3. Phép kiểm số lượng × đơn giá = thành tiền và cộng dòng = dòng tổng có bắt được số đọc sai không?
- Phạm vi: 26 trang scan của 12 file, gồm văn bản (2 file, 3 trang), danh sách và bảng giá (2 file, 4 trang), hoá đơn, báo giá, đơn đặt hàng (5 file, 12 trang), file trộn bảng và văn bản (3 file, 7 trang); 2 file tiếng Anh.
- Bảng số chính tính trên 6 trang của 3 file: bảng giá vật liệu (2 trang), hoá đơn thực phẩm (1 trang), báo giá cải tạo nhà (3 trang). 20 trang còn lại thuộc file có sheet rộng hơn khổ giấy, một dòng in sang hai trang, nên chấm riêng (mục 3).
- Model thử nghiệm, mỗi model đọc mỗi trang một lần, cùng luồng của LocalAI (LocalAI tự chuyển trang PDF thành ảnh rồi gọi OCR):
  - HunyuanOCR: model OCR LocalAI đang dùng.
  - OvisOCR3: model OCR 0,8 tỷ tham số, đặt vào đúng chỗ gọi HunyuanOCR.

Đo rồi loại trước Ngày 7, trên báo giá Estimate và tài liệu hướng dẫn (không phải 26 trang này): LightOnOCR-3 1B (đổi chữ Hán sang chữ Trung), Xiaomi-OCR-0 (bỏ phần đầu và cuối trang: số báo giá, ngày), Sarashina2.2-OCR (không chạy được bằng vLLM, chậm), LightOnOCR-3 4B (cần khoảng 12 GB GPU, vượt giới hạn).

## 2. Kết luận

**Phương án đề xuất:** dùng OvisOCR3 thay HunyuanOCR ở bước đọc ảnh trong luồng của LocalAI; các bước khác giữ nguyên.

**Vì sao không giữ HunyuanOCR?** HunyuanOCR bỏ cả phần trang mà vẫn kết thúc bình thường, không báo lỗi. Ở hoá đơn thực phẩm, model chỉ ghi tên hàng, bỏ hết cột ngày, số lượng, đơn giá, thành tiền; người dùng sẽ tưởng trang đã được đọc đủ. OvisOCR3 đọc đủ các cột đó, lỗi còn lại là nhầm từng ký tự.

- Khả năng ra bảng: OvisOCR3 đáp ứng (tìm thấy 7/8 bảng); HunyuanOCR đáp ứng một phần (5/8, bỏ bảng thứ hai và bảng của hoá đơn).
- Độ chính xác: OvisOCR3 đúng 228/229 số, 425/440 chữ, 217/228 ô bảng (bảng số ở mục 3).
- Tốc độ: 17,6 giây mỗi trang, chậm hơn HunyuanOCR khoảng 3 giây.
- Hạn chế: nhầm vài chữ Hán và kana; ghi đơn vị ㎡, ㎥ thành công thức; một bảng 2 cột bị ghi thành chữ thường; như HunyuanOCR, gộp hai bảng có đường nối thành một (mục 4.6).
- Phép kiểm tính tiền: không bắt được lỗi nào, vì không dòng bảng nào bị đọc sai số: lỗi thật trên các trang này là bỏ sót. Phép kiểm báo nhầm 2 lần ở bảng thuế theo thuế suất, nơi dòng tổng không phải tổng các dòng phía trên.

## 3. Xếp hạng model

OvisOCR3 đứng đầu ở mọi chỉ số trừ tốc độ.

| Hạng | Model | Khả năng đọc đủ trang | Ưu điểm | Hạn chế |
|---|---|---|---|---|
| 1 | OvisOCR3 | Đáp ứng | Đọc đủ cột số và khối tổng; ra bảng HTML | Nhầm vài ký tự; ㎡ ghi thành công thức |
| 2 | HunyuanOCR | Đáp ứng một phần | Nhanh hơn khoảng 3 giây mỗi trang | Bỏ cả phần trang mà không báo |

**Số đo** (6 trang bảng chính, 3 file):

| Model | Chữ | Số (từ 3 chữ số) | Ô bảng đúng | Giây / trang |
|---|---|---|---|---|
| OvisOCR3 | **425/440** | **228/229** | **217/228** | 17,6 |
| HunyuanOCR | 346/440 | 155/229 | 113/228 | 14,8 |

Giây / trang là trung bình trên cả 26 trang. Trên 20 trang còn lại, thứ tự không đổi: chữ 1117/1133 so với 1105/1133, số 285/317 so với 261/317, ô bảng 367/370 so với 365/370.

### 3.1 Lỗi nhận dạng ký tự (6 trang bảng chính)

HunyuanOCR sai vì bỏ sót: gần hết lỗi là số hoặc chữ không đọc ra. OvisOCR3 chỉ nhầm lẻ tẻ.

| Loại lỗi | HunyuanOCR | OvisOCR3 |
|---|---|---|
| Số không đọc ra (229 số) | 65 | 1 |
| Số nhầm chữ số / thiếu, thừa chữ số | 6 / 3 | 0 / 0 |
| Chữ không đọc ra (369 ô chữ từ 2 ký tự) | 71 | 11 |
| Chữ đọc một phần | 13 | 2 |
| Nhầm chữ Hán / nhầm ký tự khác | 0 / 0 | 1 / 1 |
| Đổi sang chữ Trung giản thể | 0 | 0 |

9 lỗi nhầm hoặc thiếu chữ số của HunyuanOCR đều ở hoá đơn thực phẩm, nơi model bỏ cả cột số tiền: số cần tìm không có, nên bị so với một số khác trên trang (mã bưu chính, ngày).

### 3.2 Cấu trúc bảng (6 trang bảng chính, 8 bảng)

| | HunyuanOCR | OvisOCR3 |
|---|---|---|
| Bảng tìm thấy | 5/8 | 7/8 |
| Hai ô cùng hàng, đúng thứ tự | 211/211 | 440/440 |
| Hai ô cùng cột, đúng thứ tự | 447/459 | 747/790 |
| Bảng bị gộp / bị tách | 0 / 0 | 0 / 0 |

Ô bảng đúng ở bảng số đo phía trên (217/228 so với 113/228). Hàng và cột chỉ tính trên các bảng model đọc ra, nên HunyuanOCR đúng hết hàng vì đọc ít bảng hơn. Bảng OvisOCR3 bỏ sót là bảng 2 cột 設定値 bị ghi thành chữ thường (mục 4.4).

### 3.3 Phép kiểm số liệu (6 trang bảng chính)

| | HunyuanOCR | OvisOCR3 |
|---|---|---|
| Bảng kiểm được | 3 | 10 |
| Dòng kiểm số lượng × đơn giá | 6 | 32 |
| Dòng tổng kiểm được | 6 | 14 |
| Bắt được số đọc sai | 0 | 0 |
| Báo nhầm | 0 | 2 |

Không dòng bảng nào bị đọc sai số nên phép kiểm không có gì để bắt; 18 dòng hàng của hoá đơn do OvisOCR3 đọc đều qua phép số lượng × đơn giá. HunyuanOCR có ít dòng kiểm được vì bỏ cả cột số. 2 lần báo nhầm ở bảng thuế theo thuế suất (mục 4.5).

## 4. Lỗi ghi nhận: HunyuanOCR bỏ sót phần trang

### 4.1 Hoá đơn: bỏ hết các cột số

File hoá đơn thực phẩm (18 dòng hàng): HunyuanOCR chỉ ghi cột tên hàng, bỏ các cột ngày, số phiếu, số lượng, đơn vị, đơn giá, thành tiền, thuế suất; không ra bảng nào.

- Nguyên nhân: model tự bỏ phần trang và vẫn kết thúc bình thường, không phải do hết độ dài trả lời. Model còn thêm một câu tiếng Trung không có trên trang ở đầu bài: 「以下是整理好的文字信息。」.
- Hướng xử lý: dùng OvisOCR3; trang này OvisOCR3 đọc đủ cả 18 dòng.

Trang scan (phần bảng hàng):
**[KÉO ẢNH: d7_c3_hoa_don_scan.png]**

Dòng hàng đầu tiên, trên scan và trong đầu ra của hai model:

| Cột | Trên scan | HunyuanOCR | OvisOCR3 |
|---|---|---|---|
| 日付 | 10/2 | (không có) | 10/2 |
| 品名 | 鶏もも肉 2kg※ | 鶏もも肉 2kg※ | 鶏もも肉 2kg※ |
| 数量 | 6 | (không có) | 6 |
| 単価 | 2,380 | (không có) | 2,380 |
| 金額 | 14,280 | (không có) | 14,280 |

### 4.2 Bảng giá: bỏ bảng thứ hai

File bảng giá vật liệu xây dựng: trang có hai bảng (■ 合板・ボード類 và ■ 断熱材). HunyuanOCR chỉ ghi bảng đầu, dừng sau dòng CB-1210; bỏ tiêu đề trang, dòng tên công ty, cả bảng ■ 断熱材 và phần chú thích: 30 chữ, 35 số không đọc ra.

- Nguyên nhân: như 4.1, model dừng bình thường mà không báo thiếu.
- Hướng xử lý: dùng OvisOCR3; OvisOCR3 đọc đủ cả hai bảng, kể cả 3 hàng tiêu đề cột lồng nhau.

Trang scan (hai bảng; HunyuanOCR bỏ toàn bộ bảng ■ 断熱材 phía dưới):
**[KÉO ẢNH: d7_b3_bang_gia_scan.png]**

| Dòng đầu bảng ■ 断熱材 | Đầu ra |
|---|---|
| Trên scan | IN-GW50 · グラスウール 16K · 50 · 430 · 1370 · 4,680 · 5,148 · 3,650 · 4,015 |
| HunyuanOCR | (không có: đầu ra dừng ở bảng thứ nhất) |
| OvisOCR3 | IN-GW50 · グラスウール 16K · 50 · 430 · 1370 · 4,680 · 5,148 · 3,650 · 4,015 |

### 4.3 Báo giá: bỏ khối tổng

File báo giá cải tạo nhà, trang 2: HunyuanOCR đọc đủ 7 dòng hàng nhưng bỏ khối 小計 1,062,900 / 消費税(10%) 106,290 / 合計 1,169,190, và chép khối người gửi lặp lại sang 7 cột. OvisOCR3 đọc khối tổng thành một bảng riêng, đủ 3 dòng.

Trang scan (bảng hàng và khối tổng bên dưới; HunyuanOCR bỏ khối tổng):
**[KÉO ẢNH: d7_c4_bao_gia_scan.png]**

Đầu ra phần khối tổng:

| | 小計 | 消費税(10%) | 合計 |
|---|---|---|---|
| Trên scan | 1,062,900 | 106,290 | 1,169,190 |
| HunyuanOCR | (không có) | (không có) | (không có) |
| OvisOCR3 | 1,062,900 | 106,290 | 1,169,190 |

### 4.4 Lỗi của OvisOCR3

- Nhầm ký tự: ロックウール thành ロッタウール (bảng giá); 使い捨て容器 丼用 thành 并用 (hoá đơn).
- Đơn vị ㎡ ghi thành công thức `$m^{2}$` (10 ô của báo giá cải tạo nhà); ㎥ ghi thành `$m^{{2}}$`, sai cả số mũ.
- Bảng 2 cột 設定値 (bảng giá, trang 2) ghi thành chữ thường, theo cột chứ không theo hàng: 0/5 ô bảng.

### 4.5 Phép kiểm tính tiền báo nhầm ở bảng thuế

Hoá đơn thực phẩm có bảng tổng theo thuế suất: 8%対象 小計 139,280 · 8% 消費税 11,142 · 10%対象 小計 45,860 · 10% 消費税 4,586 · 小計（税抜）185,140 · 合計（税込）200,868. Bảng đọc đúng, nhưng phép cộng dòng lấy các dòng phía trên làm phần cộng nên báo nhầm 2 dòng tổng.

- Hướng xử lý: để người kiểm xem; không sửa số.

### 4.6 Bảng có đường nối: cả hai model gộp hai bảng làm một

Đo thêm trên 3 trang scan của các file có hai bảng đặt sát nhau và nối bằng ô gộp có viền (ngoài 26 trang): báo giá chuyển văn phòng, báo giá thuê thiết bị bếp, danh sách học sinh theo câu lạc bộ. Đây là cùng loại bảng mà công cụ đọc Excel (Ngày 3) và PDF có lớp chữ (Ngày 6) cũng gộp làm một.

| Trang | Bảng bị gộp (HunyuanOCR / OvisOCR3) | Ô bảng đúng: HunyuanOCR | Ô bảng đúng: OvisOCR3 |
|---|---|---|---|
| Báo giá chuyển văn phòng | có / có | 44/46 | 45/46 |
| Báo giá thuê thiết bị bếp | có / có | 41/41 | 39/41 |
| Danh sách học sinh | có / có | 49/49 | 49/49 |

- Kết quả: cả 3 trang, cả hai model đều gộp hai bảng thành một bảng; chữ và số trong ô vẫn đọc gần đủ.
- Ví dụ báo giá chuyển văn phòng: OvisOCR3 ra một bảng với dòng tiêu đề 「品名 | 単価 | 数量 | 金額 | 作業内容 | 単価 | 数量 | 金額」 (cột của cả hai bảng), dòng nhóm 「A：本社 5F 執務室」 chép sang cả 8 cột. HunyuanOCR còn đưa cả phần đầu trang (見積番号, 御見積書, 作成日) vào cùng bảng, chép lặp sang mọi cột.
- Nguyên nhân: ô gộp có viền in thành đường kẻ liền nối hai bảng, nên trên ảnh trông như một lưới chung.
- Hướng xử lý: để người rà soát, như ở Ngày 3 và Ngày 6; số trong ô vẫn dùng được.

Trang scan (hai bảng 「什器・備品 内訳」 và 「作業・運搬 内訳」 đặt cạnh nhau, dòng nhóm A–D trải ngang qua cả hai):
**[KÉO ẢNH: d7_c5_bang_noi_scan.png]**

Đầu ra thật của hai model (vài dòng đầu của bảng, nguyên như model ghi ra):
**[KÉO ẢNH: d7_c5_out_ovis.png]**
**[KÉO ẢNH: d7_c5_out_hy_top.png]**
**[KÉO ẢNH: d7_c5_out_hy_rows.png]**

### 4.7 Các trường hợp nhận diện chính xác (OvisOCR3)

- 18 dòng hàng của hoá đơn: đủ số lượng, đơn giá, thành tiền; mọi dòng qua phép số lượng × đơn giá = thành tiền.
- Số âm in bằng dấu ▲ (▲3,000, ▲50,000) giữ đúng.
- Bảng giá có 3 hàng tiêu đề cột lồng nhau (寸法 → 厚 / 幅 / 長さ; 価格 → 一般 / 工務店 → 税抜 / 税込): đúng hàng, đúng cột.

## 5b. Phương án đề xuất chạy thế nào

1. LocalAI chuyển từng trang PDF scan thành ảnh.
2. OvisOCR3 đọc ảnh ra chữ và bảng (bảng HTML hoặc Markdown); LocalAI giữ bước thử lại và làm sạch chữ như cũ.
3. Phép kiểm chạy trên mọi bảng đọc ra: số lượng × đơn giá = thành tiền, cộng dòng = dòng tổng; chỗ lệch được gắn cờ cho người kiểm, không sửa số.

Xem từng trang trên /days, mục D7: ảnh scan đặt cạnh đầu ra của từng model, kèm các ô đọc sai.

## 5c. Tài nguyên và cấu hình chạy

Cả hai model chạy trên GPU (NVIDIA RTX 4060 Ti 16 GB; Intel Core i5-14400F, 30 GB RAM), qua luồng LocalAI.

| Model | Thời gian mỗi trang (trung bình 26 trang) |
|---|---|
| HunyuanOCR | 14,8 giây |
| OvisOCR3 | 17,6 giây |

Phiên bản: HunyuanOCR (cấu hình LocalAI đang dùng), OvisOCR3 0,8 tỷ tham số chạy bằng vLLM.
