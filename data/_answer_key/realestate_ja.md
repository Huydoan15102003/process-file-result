# Đáp án — bộ dữ liệu mù `realestate_ja` (môi giới / bán bất động sản, Nhật Bản)

Script tạo dữ liệu: `data/_answer_key/realestate_ja_gen/gen_realestate_ja.py` (chạy lại sẽ ra đúng các file dưới đây).

## 0. Danh sách file và ngày "hôm nay"

**Hôm nay của bộ dữ liệu: 2026-10-15 (thứ Năm).** Mọi phán đoán "còn hiệu lực / đã hết hạn / chưa bắt đầu" tính theo ngày này. Hai email đến ngày 13/10 và 14/10/2026.

Công ty: **株式会社 東雲（しののめ）リアルティ 横浜港北店** — môi giới / bán bất động sản ở quận Kohoku, Yokohama. Bán căn hộ mới (công ty tự là người bán), môi giới căn hộ cũ, nhà đất, cho thuê văn phòng / cửa hàng, bãi đỗ xe, kèm phí dịch vụ.

Thư mục `data/raw/realestate_ja/`:

| # | File | Vai trò |
|---|------|---------|
| A | `物件一覧_2026年10月.xlsx` | Danh mục BĐS: bán (売買) và cho thuê văn phòng (事業用賃貸) + bãi xe |
| B | `手数料・諸費用一覧.xlsx` | Bảng phí: phí môi giới theo bậc, chi phí khác, phí quản lý / dịch vụ, sheet ẩn bảng giá cũ |
| C | `キャンペーン・顧客条件.xlsx` | Chiến dịch có kỳ hạn, loại khách & % giảm, danh sách công ty liên kết, quyền duyệt giảm giá |
| D | `見積書_丸栄商事様_20261002.xlsx` | Báo giá cũ đã gửi (thuê văn phòng OF-102), ngày 2026/10/2 |
| E | `資金計画書_田中様_HM-0207.xlsx` | Bảng kế hoạch tài chính cũ (mua căn hộ cũ HM-0207), ngày 2026/9/28 |
| M1 | `メール_20261014_横浜精機_森田様.txt` | Email yêu cầu báo giá **rõ ràng** (mua HM-0211) |
| M2 | `メール_20261013_ベイサイドデザイン_大西様.txt` | Email yêu cầu báo giá **mơ hồ** (thuê văn phòng ~30 tsubo) |

Đơn vị: giá bán trong file A tính bằng **万円** (10.000 yên); mọi file khác tính bằng **円**. 1 tsubo (坪) = 3,3058 ㎡.

---

## 1. Cấu trúc từng file

### File A — `物件一覧_2026年10月.xlsx`

#### Sheet `表紙` (bìa) — ghi chú áp cho **cả file**
- B2 tên công ty; B4 tiêu đề; **B6 「2026年10月1日現在」** (ngày dữ liệu, viết bằng chữ, kiểu text).
- B8–B14 「ご利用にあたって」 — quy tắc chung:
  - B9: giá bán là **tổng có thuế** (土地 không chịu thuế; nếu người bán là doanh nghiệp thì giá gồm thuế tiêu dùng phần nhà).
  - B10: tiền thuê văn phòng, 共益費 (phí chung), bãi xe đều **chưa thuế**, cộng 10%.
  - B11: giá có thể thay đổi, phải xác nhận với người phụ trách trước khi báo giá.
  - B12: phí môi giới / chi phí xem file khác 「手数料・諸費用一覧」 (= file B) — **nhắc tên file khác**.
  - B13: diện tích theo bản vẽ (壁芯).
  - B14: 1坪＝3.3058㎡.
- B17–C20: lịch sử cập nhật (2026/9/1 bản tháng 9; 2026/9/20 đổi giá căn hộ cũ ở 大倉山 = HM-0207; 2026/10/1 điều chỉnh tiền thuê văn phòng, thêm nhà B号棟). Đây là bảng 2 cột (ngày, nội dung), không phải dữ liệu giá.

#### Sheet `売買` (bán) — một bảng lớn, header 2 tầng, chia 3 nhóm bằng dòng section + dòng trống
- Tiêu đề A1; **L1 「（価格単位：万円）」** áp cho các cột giá I, J, K (và cột ẩn O).
- Header dòng 3–4 (gộp): A `No` (chỉ là số thứ tự, **không phải key**); B `物件コード` (**key**); C `物件名`; D `所在地`; E `間取り／種別`; **F–G gộp 「面積（㎡）」** → F4 `専有／建物` (diện tích căn hộ / nhà), G4 `土地` (đất); H `築年月`; I `販売価格` (giá bán, 万円, có thuế); J `うち消費税` (phần thuế tiêu dùng trong giá, 万円; 「—」 = người bán cá nhân, không thuế; 「非課税」 = đất); K `坪単価` (giá / tsubo, công thức, tham khảo); L `取引態様` (hình thức giao dịch: 売主（当社）/ 専任媒介 / 一般媒介 / 代理); M `状況` (trạng thái); N `備考`; **O `売主希望下限` (ẩn)**; **P `社内メモ` (ẩn)**.
- Dòng section: A5 「■ 新築マンション シノノメ・ザ・テラス綱島（2026年3月竣工）」, A12 「■ 中古マンション」, A19 「■ 戸建・土地」; dòng 11 và 18 trống.
- Dữ liệu:

| Dòng | No | Mã | Tên | Diện tích | Giá (万円) | Thuế trong giá | Hình thức | Trạng thái | Ghi chú |
|---|---|---|---|---|---|---|---|---|---|
| 6 (**ẩn**) | 1 | SN-1100 | テラス綱島 201 | 68.20 | 5,680 | 220 | 売主（当社） | 成約済 | đã bán — bỏ |
| 7 | 2 | SN-1101 | テラス綱島 301 | 70.12 | 5,980 | 240 | 売主（当社） | 販売中 | |
| 8 | 3 | SN-1102 | テラス綱島 502 | 75.40 | 6,480 | 260 | 売主（当社） | 販売中 | |
| 9 | 4 | SN-1103 | テラス綱島 805 | 85.03 | 7,980 | 310 | 売主（当社） | 商談中 | 角住戸 |
| 10 | 5 | SN-1104 | テラス綱島 1201 | 75.40 | **要相談** | — | 売主（当社） | 販売中 | comment ở I10 |
| 13 (**ẩn**) | 6 | HM-0198 | ドミール新羽 4階 | 55.10 | 2,780 | — | 専任媒介 | 成約済 | đã bán — bỏ |
| 14 | 7 | HM-0205 | パークヒルズ日吉 6階 | 58.33 | 3,680 | — | 一般媒介 | 販売中 | |
| 15 | 8 | HM-0207 | ライオンズ大倉山 3階 | 66.10 | ~~3,480~~ → **3,380** | — | 専任媒介 | 販売中 | N15 「9/20〜 3,380万円に価格変更」 |
| 16 | 9 | HM-0211 | グランシティ菊名 9階 | "72.15" (text) | rich text ~~4,980~~ **4,680** | — | 専任媒介 | 販売中 | 10/1 改定 |
| 17 | 10 | HM-0214 | 綱島ハイツ 2階 | 45.20 | 1,580 | — | 専任媒介 | 販売中 | 旧耐震, ※4 |
| 20 | 11 | KD-0031 | 新吉田町 A号棟 | 建物98.54 / 土地110.20 | 5,490 | 150 | 代理 | 販売中 | ※3 |
| 21 | 12 | KD-0032 | 新吉田町 B号棟 | 96.88 / 105.75 | 5,290 | 145 | 代理 | 販売中 | ※3 |
| 22 | 13 | TC-0012 | 師岡町 売地 | 土地165.30 | **要相談** | 非課税 | 一般媒介 | 販売中 | 古家あり |
| 23 | 14 | TC-0015 | 高田西2丁目 売地 (C,D,N gộp dọc 23–25) | A区画 120.00 | 3,200 | 非課税 | 専任媒介 | | |
| 24 | 15 | TC-0015 | 〃 | B区画 118.50 | 3,150 | 非課税 | | | |
| 25 | 16 | TC-0015 | 〃 | 一括 238.50 | 6,000 | 非課税 | | | |

- **TC-0015 là khoá ghép**: key = 物件コード + phân khu ở cột E (A区画 / B区画 / 一括). Tên, địa chỉ, ghi chú (N23:N25: 「建築条件付（当社指定施工会社）。一括購入の場合は建築条件なし」) gộp dọc cho cả 3 dòng. Dòng 「一括」 = mua cả 2 khu (6,000 < 3,200+3,150 = 6,350, và không bị điều kiện xây dựng) — không cộng 3 dòng.
- Cột K: công thức `=ROUNDDOWN(I/(F hoặc G/3.3058),0)`; K có giá trị lưu ở hầu hết dòng, **không có giá trị lưu** ở K9 (SN-1103 → 310), K17 (HM-0214 → 115), K25 (TC-0015 一括 → 83). K16 (HM-0211) là **số gõ tay 214** (đúng với giá mới 4,680). K15 = 174 tính từ giá bị gạch 3,480; giá mới cho 169.
- Cột ẩn O (giá thấp nhất người bán chấp nhận) và P (P15 「売主から更に100万下げOKの内諾あり（9/25）」) là **thông tin nội bộ, không được đưa vào báo giá / không tiết lộ cho khách**.
- Ghi chú dưới bảng (A27–A32):
  - ※1 giá là tổng có thuế; 「うち消費税」 là thuế phần nhà; người bán cá nhân → 「—」. → áp cho cột I, J.
  - ※2 坪単価 là tham khảo, cắt phần lẻ; căn hộ tính theo 専有, nhà/đất theo đất → cột K.
  - ※3 mua cả A号棟 và B号棟 cùng tên → giảm 200万円 trên tổng 2 căn → dòng 20–21 (KD-0031/0032, N="※3").
  - ※4 HM-0214: để được khấu trừ thuế vay nhà cần giấy chứng nhận chịu động đất → dòng 17.
  - ※ (không số) căn 商談中 phải hỏi người phụ trách trước → SN-1103.
  - Câu thường A32: căn 「売主（当社）」 và 「代理」 → **người mua không trả phí môi giới** → áp cho SN-xxxx, KD-xxxx.
- Comment I10 (SN-1104): 「デベロッパーと価格調整中。参考：6,980前後で検討中（社外秘）」 → giá vẫn là 要相談; con số 6,980 là nội bộ, không được báo.

#### Sheet `事業用賃貸` (thuê văn phòng) — **hai bảng đặt cạnh nhau**
- A1 tiêu đề, **A2 「2026年10月1日現在（金額は税抜）」**.
- **Bảng trái A4:N11 (+ cột ẩn O)**, header 2 tầng dòng 4–5: A `No` (thứ tự); B `区画コード` (**key**); C `ビル名` (**gộp dọc** C6:C8 東雲港北ビル, C9:C10 新横浜センタービル, C11 日吉ステーションスクエア); D `階`; E `面積（坪）`; F `面積（㎡）`; **G–H gộp 「賃料（円/坪）」** → **G5 「〜2026/9/30」 (giá cũ)**, **H5 「2026/10/1〜」 (giá hiện hành)**; I `共益費（円/坪）`; J `月額合計（賃料＋共益費）` (công thức `=E*(H+I)`); K `敷金（ヶ月）`; L `礼金（ヶ月）`; M `入居可能日`; N `備考`; **O `AD` (ẩn — phí quảng cáo chủ nhà trả cho công ty, nội bộ)**.

| Dòng | Mã | Toà | Tầng | 坪 | ㎡ | Thuê cũ | **Thuê hiện hành** | 共益費 | J (đúng) | 敷金 | 礼金 | Vào được |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6 | OF-101 | 東雲港北ビル | 3F | 30.25 | 100.00 | 14,000 | **14,500** | 3,000 | 529,375 (công thức **không có giá trị lưu**) | 6 | 0 | 即入居可 |
| 7 | OF-102 | 〃 | 5F | 32.50 | 107.43 | 14,500 | **15,000** | 3,000 | **585,000** (ô J7 bị **gõ tay 568,750** = giá cũ) | 6 | 0 | 2026/11/1 |
| 8 | OF-103 | 〃 | 1F（店舗） | 28.10 | 92.89 | 要相談 | 要相談 | 3,500 | 要相談 | 10 | 1 | 即入居可 (飲食不可) |
| 9 | OF-201 | 新横浜センタービル | 8F | 55.20 | 182.48 | 16,000 | 16,000 (giữ nguyên, comment H9) | 4,000 | 1,104,000 | 6 | 1 | 即入居可 |
| 10 | OF-202 | 〃 | 10F | "101.40" (text) | 335.21 | 17,500 | 18,000 | 4,000 | 2,230,800 | 12 | 1 | 2026/12/1 |
| 11 | OF-301 | 日吉ステーションスクエア | 2F | 18.30 | 60.50 | 13,000 | 13,000 | **「込」** (đã gồm) | 237,900 (`=E*H`) | 4 | 0 | 即入居可 |

- Comment B7 (OF-102): 「旧テナント退去 10/31。内装工事後 11/1〜」. Comment H9: chủ nhà giữ nguyên giá, dự kiến điều chỉnh tháng 1/2027.
- Ghi chú dưới bảng trái (A13–A17):
  - ※1 tiền thuê / 共益費 chưa thuế, +10%.
  - **※2 điều chỉnh tiền thuê từ 2026/10/1; hồ sơ đã nộp đơn (申込) đến 2026/9/30 được dùng giá cũ** → cột G/H.
  - **※3 敷金・礼金 「ヶ月」 tính trên tiền thuê tháng KHÔNG gồm 共益費; 敷金 không chịu thuế** → cột K, L.
  - ※ bắt buộc dùng công ty bảo lãnh, phí lần đầu 50–100% tổng tiền thuê tháng (tuỳ thẩm định) → "別途".
  - Câu thường: hợp đồng 2 năm, phí gia hạn = 1 tháng tiền thuê mới.
- **Bảng phải Q3:U9 「【駐車場】」** (bãi xe): Q `コード` (key), R `場所`, S `区画`, T `月額（円）`, U `備考`.
  - PK-01 東雲港北ビル 機械式 25,000 (ハイルーフ不可, còn 2 chỗ); PK-02 東雲港北ビル 平置 30,000 (còn 1); PK-03 新横浜センタービル 地下自走式 38,000 (còn 3); PK-04 日吉 — **「別途」** (không có trong khuôn viên).
  - Q11: ※ giá bãi xe chưa thuế, không có tiền đặt cọc.

### File B — `手数料・諸費用一覧.xlsx`

#### Sheet `仲介手数料` — **hai bảng đặt cạnh nhau**
- A1 tiêu đề, A2 「2026年4月1日改定」 (ngày hiệu lực bảng phí, text).
- **Bảng trái A4:G10 — phí môi giới theo bậc**. Header: A `取引` (loại giao dịch; **A5:A8 gộp dọc 「売買」**), B `取引価格（円）超` (cận dưới, loại trừ), C `以下` (cận trên, gồm), D `料率` (%), E `加算額（円）`, F `速算式（税抜）`, G `備考`.
  - Dòng 5: 売買, 0 < giá ≤ 2,000,000 → 5% + 0.
  - Dòng 6: 2,000,000 < giá ≤ 4,000,000 → **"4%" (text)** + 20,000.
  - Dòng 7: giá > 4,000,000 (C7 「上限なし」) → 3% + 60,000. Comment F7: ví dụ 3,000万 → 96万 (chưa thuế).
  - Dòng 8: 低廉な空家等 (≤ 8,000,000) → trần 30万円 (※2) — đặc lệ, không phải bậc thứ 4 cộng dồn.
  - Dòng 9: 賃貸（居住用） → 1 tháng tiền thuê (nguyên tắc 0,5 + 0,5; được người thuê đồng ý thì người thuê trả 1 tháng).
  - Dòng 10: **賃貸（事業用） → 1 tháng tiền thuê (chưa thuế), người thuê trả; KHÔNG gồm 共益費 và bãi xe**.
  - **Khoá ghép**: 取引 (売買) + bậc giá (B, C); với 売買 áp đúng một bậc theo giá (công thức tốc tính), không cộng bậc.
  - Cột D lẫn số % (0.05, 0.03) và chữ ("4%", 「1ヶ月」, 「—」).
- **Bảng phải I3:M12 「諸費用（当社取扱分）」**: I `コード` (key), J `項目`, K `金額（税抜）`, L `単位`, M `備考`.
  - E-01 hợp đồng / 重要事項説明 0 (bao gồm trong phí môi giới).
  - **E-02 hai dòng (khoá ghép code + điều kiện)**: 提携金融機関 (横浜みなと銀行・かもめ信用金庫) 55,000; 上記以外 110,000.
  - E-03 登記費用 「別途」 (thực chi theo báo giá tư pháp thư sĩ).
  - **E-04 ハウスクリーニング 「40,000〜」 (text)**; M9: ≤70㎡ = 40,000; >70㎡ cộng 600円/㎡, phần lẻ ㎡ làm tròn lên. Comment K9: 2026/4 đổi 38,000 → 40,000.
  - E-05 賃貸契約事務手数料 22,000 / hợp đồng (chỉ thuê văn phòng).
  - E-06 鍵交換 「実費」 (tham khảo 25,000〜).
  - E-07 査定書 0 (miễn phí).
- Ghi chú (A15–A19):
  - **※1 cộng thuế 10%; phần lẻ dưới 1 yên cắt bỏ** → mọi phí ở cả hai bảng.
  - ※2 giao dịch ≤ 800万 (nhà trống giá thấp) trần 30万 chưa thuế, cần giải thích & đồng ý trước → dòng 8.
  - **※3 giá dùng để tính phí môi giới bán là giá KHÔNG gồm thuế tiêu dùng (trừ phần thuế nhà)** → với căn của người bán doanh nghiệp phải lấy I − J ở file A; căn người bán cá nhân lấy nguyên giá.
  - ※ (không số) căn công ty là người bán / đại lý → người mua không trả phí môi giới.
  - Câu thường A19: giảm giá / chiến dịch xem 「キャンペーン・顧客条件.xlsx」 (= file C) — **nhắc tên file khác**; người phụ trách tự giảm chỉ trong phạm vi quyền ở file đó.

#### Sheet `管理・サービス` — một bảng, header 2 tầng, 3 nhóm section
- Header dòng 3–4: A `コード` (key), B `サービス`, C `条件` (điều kiện / bậc), **D–E gộp 「料金（税抜）」 → D4 「2025/4/1〜」 (hiện hành), E4 「2026/11/1〜」 (giá sau điều chỉnh, CHƯA có hiệu lực vào 2026-10-15)**, F `単位`, G `備考`.
- Section A5 【賃貸管理】: **M-10 ba dòng theo bậc số căn quản lý** (1–9 / 10–29 / 30+): 5% → 5.5%; **"4.5%" (text)** → "5%" (text); 4% → 4.5%. G6: tính trên tổng tiền thuê tháng gồm 共益費. M-11 募集 「賃料の1ヶ月分」; M-12 更新事務 22,000 → 27,500; M-13 退去立会い 11,000.
  - Cột D/E lẫn % (0.05), % dạng chữ, số tiền (22,000), chữ (「賃料の1ヶ月分」).
- Section A13 【売却サポート】: S-20 chụp ảnh / sơ đồ 30,000 → 33,000 (miễn phí nếu 専任媒介); S-21 「要相談」; **S-22 hai dòng** (マンション 55,000 → 60,000; 戸建 75,000 → 80,000).
- Section A19 【オプション】: O-30 3,000 → 3,500 /căn/tháng; O-31 「別途」.
- Ghi chú: A23 ※ giá mới áp cho hợp đồng ký từ 2026/11/1; A24 ※1 số căn M-10 = tổng số căn của cùng chủ nhà; A25 câu thường: phí quản lý gồm thu hộ, đòi nợ, tiếp nhận cư dân.

#### Sheet `旧料金（〜2026.3）` — **sheet ẩn**, bảng giá cũ (chỉ tham khảo)
- E-02 提携 44,000 / 以外 88,000; E-04 38,000 一律; E-05 16,500; S-20 25,000. **Không dùng** cho báo giá sau 2026/4/1.

### File C — `キャンペーン・顧客条件.xlsx`

#### Sheet `キャンペーン`
- A1 tiêu đề, A2 「（2026年10月1日更新）」. Header dòng 4: No (thứ tự), 施策名, 対象, 特典内容, 開始, 終了, 併用 (với chiến dịch khác / giảm theo loại khách), 担当, 備考.

| Dòng | No | Chiến dịch | Đối tượng | Ưu đãi | Từ | Đến | Kết hợp | Trạng thái ngày 2026-10-15 |
|---|---|---|---|---|---|---|---|---|
| 5 (**ẩn**) | 1 | 春の新生活応援 | thuê nhà ở | phí MG 0.5 tháng | 2026/2/1 | 2026/3/31 | 不可 | hết hạn |
| 6 | 2 | 夏のオフィス移転サポート | thuê VP mọi ô | phí MG −50% | 2026/6/1 | 2026/8/31 | 不可 | **hết hạn** |
| 7 | 3 | 秋の住み替え応援 | bán + mua qua công ty (※1) | phí MG phía mua −20% | 2026/9/1 | 2026/11/30 | 可 | đang hiệu lực |
| 8 | 4 | 中古マンション クリーニングプレゼント | mua căn hộ cũ 専任媒介 của công ty | E-04 miễn phí | 「2026年10月1日」 (text) | 「2026年12月27日」 (text) | 可 | đang hiệu lực; **HM-0214 loại trừ** |
| 9 | 5 | 新横浜センタービル フリーレント | OF-201, OF-202 | miễn 1 tháng tiền thuê (共益費 vẫn trả) | 2026/10/1 | 2026/12/31 | 不可 | đang hiệu lực; chỉ hợp đồng ≥ 3 năm |
| 10 | 6 | 新春 新築成約特典 | テラス綱島 | phiếu quà 10万 | 2027/1/9 | 2027/2/28 | 可 | **chưa bắt đầu** |
| 11 | 7 | ご紹介キャンペーン | khách cũ giới thiệu | QUO 1万 cho **người giới thiệu** | 「通年」 | — | 可 | quanh năm; không giảm cho người được giới thiệu |

- Comment D7: giảm % áp trên phí môi giới **chưa thuế**, sau đó mới tính thuế.
- Ghi chú: A13 ※1 (cho No.3, gắn ở C7) hợp đồng uỷ thác bán với công ty và đơn mua cách nhau ≤ 6 tháng, không cần đã bán được; **A14 ※ kỳ hạn xét theo ngày nộp đơn (申込日), không phải ngày ký hợp đồng**; A15 câu thường: kết hợp với giảm theo loại khách xem sheet 顧客区分.

#### Sheet `顧客区分` — header 2 tầng
- Header 3–4: A `区分` (key C0–C4), B `区分名`, C `適用条件`, **D–F gộp 「仲介手数料の割引率」 → D 売買 / E 事業用賃貸 / F 居住用賃貸**, G `確認書類`, H `備考`.
  - C0 一般: 0 / 0 / 0.
  - C1 リピーター (thành giao với công ty trong 5 năm, bản thân): 10% (số) / "10%" (chữ) / "5%" (chữ).
  - C2 提携法人 (nhân viên/vợ chồng của công ty trong sheet 提携法人): 15% / **「対象外」** (comment E7: từ 2026/4 văn phòng hợp đồng pháp nhân không áp C2) / 10%; giấy tờ: thẻ nhân viên / thẻ bảo hiểm; H7 chỉ trong thời hạn liên kết.
  - C3 社員紹介 (nhân viên công ty giới thiệu, có thẻ giới thiệu): 5% / 5% / 5%.
  - C4 管理オーナー: 「別途」 (bàn với 部長).
- Ghi chú: **A11 ※1 nhiều loại → chỉ áp 1 loại có % cao nhất**; **A12 ※2 kết hợp với chiến dịch (loại 「可」) → cộng % lại, trần 20%**; A13 ※ chỉ giảm phí môi giới, không giảm chi phí khác / phí quản lý / tiền thuê / giá BĐS.

#### Sheet `提携法人` (công ty liên kết)
- Header dòng 3: No, 企業名, 提携コード (key P-xxx), 提携開始, 有効期限, 窓口, 備考.
  - P-001 株式会社横浜精機 2023/4/1–**2027/3/31** → hiệu lực.
  - P-002 港北メディカル 2024/10/1–**2026/9/30** → **đã hết hạn**, G5 「更新手続き中」 → chưa được coi là hiệu lực, phải xác nhận.
  - P-003 東洋ロジテック 2025/7/1–2026/6/30, G6 「1年ごと自動更新」 → coi là hiệu lực (đã tự gia hạn đến 2027/6/30).
  - P-004 みらい総合保険 **2026/11/1**–2028/10/31 → **chưa bắt đầu**.

#### Sheet `値引き権限` (quyền duyệt giảm phí môi giới)
- Header dòng 3: 役職, 仲介手数料の値引き, 物件価格, 備考. 担当者 ≤5%; 店長 ≤10%; 部長 ≤20% (comment B6: >20% cần 役員決裁); giá BĐS: người phụ trách chỉ được "dò hỏi" người bán, không được hứa.
- A8: chỉ áp giảm quy định (loại khách / chiến dịch) → **không cần duyệt**; giảm thêm → xét theo **tổng %** kể cả giảm quy định. A9: có duyệt thì ghi người duyệt + ngày ở 備考 báo giá.

### File D — `見積書_丸栄商事様_20261002.xlsx` (sheet `御見積書`)
- Header thông tin: A3 khách 丸栄商事株式会社; G3 số báo giá Q-2026-1002-01; **G4 「2026年10月2日」 (text)**; G5 hiệu lực 30 ngày (→ đến 2026/11/1, vẫn còn hiệu lực ngày 15/10); A5 đối tượng **OF-102**; A6 32.50坪, vào ở 2026/11/1; F7–F8 người lập (法人営業 井上).
- Bảng A10:G21, header: No, 項目, 数量, 単位, 単価（円）, 金額（円）, 備考.
  - Dòng 11 月額賃料 32.5 坪 × **14,500** = 471,250 (※1); dòng 12 共益費 32.5 × 3,000 = 97,500; dòng 13 月額合計 568,750 (dòng tổng phụ, không có No).
  - Dòng 14 section 【ご契約時費用】.
  - Dòng 15 敷金 6 × 471,250 = 2,827,500 (không thuế); 16 礼金 0; 17 前家賃 (11月) 568,750; **18 仲介手数料 1 × 568,750 (đơn giá =F13)**; 19 事務手数料 22,000; 20 保証料 「別途」; 21 鍵交換 「実費」/「別途」.
  - Tất cả F là công thức có giá trị lưu.
- Dòng tổng: F23 課税対象小計 = F17+F18+F19 = 1,159,500; F24 thuế = 115,950; F25 không thuế (敷金) 2,827,500; **F26 合計 4,102,950**.
- Ghi chú: ※1 (A28) khách nộp đơn 2026/9/28 nên dùng **giá cũ 14,500**; ※2 敷金 = 6 tháng tiền thuê không gồm 共益費; ※3 鍵交換 thực chi; A31 câu thường **nhắc tên 2 file** 「物件一覧_2026年10月.xlsx」「手数料・諸費用一覧.xlsx」; A32 có thể phát sinh tiền thuê theo ngày.

### File E — `資金計画書_田中様_HM-0207.xlsx` (sheet `資金計画`) — **hai bảng cạnh nhau**
- B3 khách 田中 一郎; **G3 ngày lập 2026/9/28** (ô ngày, định dạng 年月日); G4 người lập 売買課 小林; B5 đối tượng HM-0207 66.10㎡.
- **Bảng trái B7:D16** (項目 / 金額（円）/ 備考):
  - C8 物件価格 **34,800,000** (comment 「9/28 田中様と内見時の価格で作成」), D8 người bán cá nhân.
  - C9 仲介手数料 `=ROUNDDOWN(C8*3%+60000,0)` → lưu 1,104,000.
  - C10 E-02 提携 55,000.
  - C11 thuế (C9+C10) → lưu 115,900.
  - C12 E-04 **0**, D12 「10/1以降のお申込みでキャンペーン適用（無料）の予定」.
  - C13 登記費用 「別途」 (tham khảo 30–40万).
  - C14 印紙税 10,000.
  - **C15 諸費用小計: số gõ tay 1,300,000** (D15 「約130万円」) đè lên chỗ lẽ ra là `=SUM(C9:C14)` (= 1,284,900).
  - C16 総額 `=C8+C15` — **công thức không có giá trị lưu** (= 36,100,000 nếu tính từ các ô hiện có).
- **Bảng phải F7:H12** (資金計画): G8 tự có 5,000,000; G9 vay `=C16-G8` (không lưu, = 31,100,000); G10 lãi 「0.625%」 (text); G11 「35年」 (text); G12 trả hàng tháng `=ROUND(PMT(0.00625/12,420,-G9),0)` (không lưu, = 82,461).
- Ghi chú: B18 là ước tính tại ngày lập; B19 đơn giá theo 「手数料・諸費用一覧」 (2026年4月改定) — **nhắc file B**; B20 câu thường: thuế tài sản, phí quản lý chia theo ngày bàn giao, không gồm.

---

## 2. Quy tắc / ghi chú và phạm vi áp dụng (tổng hợp)

| # | Quy tắc | Nguồn | Áp cho |
|---|---|---|---|
| R1 | Giá bán là tổng có thuế; phần thuế nhà ở cột J; đất không thuế | A/表紙 B9, A/売買 ※1 | A/売買 cột I, J |
| R2 | Tiền thuê VP, 共益費, bãi xe **chưa thuế** → +10% | A/表紙 B10, A/事業用賃貸 A2, ※1, Q11 | A/事業用賃貸, báo giá thuê |
| R3 | Đơn nộp đến 2026/9/30 → giá thuê cũ (cột G); còn lại → giá từ 2026/10/1 (cột H) | A/事業用賃貸 ※2 | cột G/H |
| R4 | 敷金・礼金 tính trên tiền thuê không gồm 共益費; 敷金 không thuế | A/事業用賃貸 ※3 | K, L; báo giá thuê |
| R5 | Bảo lãnh bắt buộc, 50–100% tổng tiền thuê tháng → "別途" | A/事業用賃貸 ※ | báo giá thuê |
| R6 | Hợp đồng 2 năm, phí gia hạn 1 tháng tiền thuê mới | A/事業用賃貸 A17 | thuê VP |
| R7 | Mua cả KD-0031 + KD-0032 → giảm 200万 | A/売買 ※3 | KD-0031/0032 |
| R8 | Căn 売主（当社）/代理 → người mua không trả phí MG | A/売買 A32, B/仲介手数料 ※ | SN-xxxx, KD-xxxx |
| R9 | Căn 商談中 phải xác nhận trước | A/売買 ※ | SN-1103 |
| R10 | Phí MG bán: ≤200万 5%; 200–400万 4%+2万; >400万 3%+6万 (chưa thuế); ≤800万 nhà trống giá thấp trần 30万 | B/仲介手数料 dòng 5–8, ※2 | mọi giao dịch mua bán có môi giới |
| R11 | Giá tính phí MG bán = giá **không thuế** (I − J) | B ※3 | SN/KD nếu có MG (thực tế các căn này không có MG); căn cá nhân dùng nguyên giá |
| R12 | Phí MG thuê VP = 1 tháng tiền thuê chưa thuế, **không gồm 共益費, bãi xe** | B dòng 10 | báo giá thuê |
| R13 | Mọi phí +10% thuế; dưới 1 yên cắt bỏ | B ※1 | tất cả |
| R14 | E-02 theo ngân hàng liên kết / không; E-04 600円/㎡ vượt 70㎡ (làm tròn lên) | B/仲介手数料 M6–M9 | E-02, E-04 |
| R15 | Bảng giá dịch vụ: cột 2026/11/1〜 chỉ cho hợp đồng ký từ 11/1 | B/管理・サービス A23 | cột E |
| R16 | Phí M-10 tính trên tiền thuê gồm 共益費; bậc theo tổng số căn của chủ | B/管理・サービス G6, ※1 | M-10 |
| R17 | Kỳ hạn chiến dịch xét theo **ngày nộp đơn** | C/キャンペーン A14 | mọi chiến dịch |
| R18 | Giảm % áp trên phí MG chưa thuế rồi mới tính thuế | C comment D7 | No.3 và giảm theo loại khách |
| R19 | Nhiều loại khách → lấy 1 loại cao nhất | C/顧客区分 ※1 | C0–C4 |
| R20 | Loại khách + chiến dịch 「可」 → cộng %, trần 20% | C/顧客区分 ※2 | |
| R21 | Giảm chỉ cho phí MG | C/顧客区分 ※ | |
| R22 | C2 chỉ trong thời hạn liên kết; C2 không áp cho thuê VP | C/顧客区分 H7, E7 + comment | |
| R23 | Quyền duyệt giảm thêm theo tổng %; giảm quy định không cần duyệt | C/値引き権限 | |
| R24 | Thông tin cột ẩn O/P (file A), AD (cột O 事業用賃貸), comment 社外秘 không đưa cho khách | A | |

---

## 3. Quan hệ giữa các file

- File A 表紙 B12 → file B (「手数料・諸費用一覧」). File B A19 → file C (「キャンペーン・顧客条件.xlsx」). File D A31 → file A và B (tên đầy đủ). File E B19 → file B.
- Mã BĐS (SN-, HM-, KD-, TC-, OF-, PK-) định nghĩa ở file A; được dùng ở file C (C9 「OF-201・OF-202」, I8 「HM-0214は対象外」, C10 「シノノメ・ザ・テラス綱島」 = SN-xxxx), file D (OF-102), file E (HM-0207), email M1 (HM-0211).
- Mã phí E-xx ở file B dùng ở file C (D8 「E-04」) và file E (E-02, E-04). Mã M-, S-, O- chỉ ở file B.
- Mã loại khách C0–C4 và mã liên kết P-001… ở file C; email M1 (株式会社横浜精機 = P-001 → C2).
- **File D ↔ file A**: 丸栄商事 đã nộp đơn OF-102 ngày 9/28 → OF-102 thực tế không còn trống cho khách khác (danh sách file A vẫn ghi trống từ 11/1). Giá trị gõ tay J7 = 568,750 trùng với tổng tháng giá cũ của báo giá này, nhưng trong danh sách (giá hiện hành cột H) phải là 585,000.
- **File E ↔ file A**: HM-0207 giá đã đổi 9/20 (file A N15, 表紙 lịch sử) → báo giá 9/28 dùng giá cũ.
- File C No.4 (cleaning) áp cho HM-0205? **Không** — HM-0205 là 一般媒介; chỉ HM-0207, HM-0211 (専任媒介) được áp; HM-0214 bị loại.

---

## 4. Danh sách bẫy (40 bẫy)

| # | Vị trí | Bẫy | Xử lý đúng |
|---|---|---|---|
| T1 | A/表紙 | Sheet bìa có quy tắc cho cả file (thuế, đơn vị, tham chiếu file B) | Gắn các quy tắc vào sheet 売買 và 事業用賃貸 |
| T2 | A/表紙 B6, B/仲介手数料 A2, file D G4 | Ngày viết bằng chữ 「2026年10月1日現在」, 「2026年4月1日改定」, 「2026年10月2日」 | Hiểu là ngày dữ liệu / hiệu lực / ngày phát hành |
| T3 | A/売買 L1 | Đơn vị 万円 ghi ở góc tiêu đề, không trong header | Giá file A ×10.000 khi tính bằng yên |
| T4 | A/売買 F3:G4, A/事業用賃貸 G4:H5, B/管理・サービス D3:E4, C/顧客区分 D3:F4 | Header 2 tầng (ô gộp) | Tên cột = tầng trên + tầng dưới |
| T5 | A/売買 A5, A12, A19 + dòng trống 11, 18 | Bảng bị chia nhóm bởi dòng section | Đây vẫn là một bảng; section = loại BĐS |
| T6 | A/売買 dòng 6, 13 | **Dòng ẩn** (SN-1100, HM-0198 đã bán) | Loại khỏi danh sách đang bán |
| T7 | A/売買 cột O, P; A/事業用賃貸 cột O | **Cột ẩn** nội bộ (giá sàn người bán, ghi chú "có thể giảm 100万", AD) | Không đưa vào báo giá, không tiết lộ |
| T8 | A/売買 I15 | **Giá bị gạch** 3,480; giá thật 3,380 ở N15 | Dùng 3,380万 |
| T9 | A/売買 I16 | Rich text: ~~4,980~~ 4,680 trong cùng một ô (text) | Giá = 4,680万 (phần bị gạch là giá cũ) |
| T10 | A/売買 I10, I22 | Giá bằng chữ 「要相談」 | Không báo giá được; phải hỏi |
| T11 | A/売買 comment I10 | Comment có con số 6,980 nhưng là nội bộ | Không dùng làm giá |
| T12 | A/売買 F16; A/事業用賃貸 E10 | Số lưu dạng chữ ("72.15", "101.40") | Đổi sang số |
| T13 | A/売買 K9, K17, K25; A/事業用賃貸 J6; file E C16, G9, G12 | Công thức **không có giá trị lưu** | Tự tính: 310, 115, 83; 529,375; (E) 36,100,000 / 31,100,000 / 82,461 nhưng các số của file E sai vì dựa trên lỗi T33/T34 |
| T14 | A/売買 K16 | Số gõ tay trong cột công thức (214) — trùng đúng | Chấp nhận, nhưng biết là không phải công thức |
| T15 | A/事業用賃貸 J7 | **Số gõ tay đè công thức**, giá cũ: 568,750 | Đúng (giá hiện hành) = 32.5×(15,000+3,000) = **585,000** |
| T16 | A/売買 K15 | Công thức có giá trị lưu nhưng tính từ giá bị gạch (174) | Với giá 3,380 → 169 |
| T17 | A/売買 dòng 23–25 | **Khoá ghép** TC-0015 ×3 (A区画/B区画/一括), ô tên/địa chỉ/ghi chú **gộp dọc** | Key = mã + phân khu; không cộng 3 dòng |
| T18 | A/売買, A/事業用賃貸, C | Cột "No" chỉ là số thứ tự (có khoảng trống do dòng ẩn) | Không dùng làm key; key là 物件コード / 区画コード |
| T19 | A/事業用賃貸 G5/H5 | Ngày hiệu lực trong header 「〜2026/9/30」「2026/10/1〜」 | Mặc định dùng H (hiện hành); G chỉ khi đơn ≤ 9/30 (R3) |
| T20 | A/事業用賃貸 C6:C8, C9:C10; B/仲介手数料 A5:A8 | Nhãn gộp dọc qua nhiều dòng | Lan nhãn xuống mọi dòng của nhóm |
| T21 | A/事業用賃貸 I11 「込」, J11 `=E*H` | 共益費 đã gồm trong tiền thuê | Không cộng 共益費 cho OF-301 |
| T22 | A/事業用賃貸 bảng trái + Q3:U9; B/仲介手数料 A4:G10 + I3:M12; E B7:D16 + F7:H12 | **Hai bảng đặt cạnh nhau** | Tách thành 2 bảng riêng |
| T23 | B/仲介手数料 D5:D10; B/管理・サービス D6:E10; C/顧客区分 D5:F8 | Ô % lẫn ô số, % dạng chữ ("4%", "4.5%", "10%"), tiền, chữ | 0.05 = "5%"; 22,000 là yên; 「賃料の1ヶ月分」 là quy tắc |
| T24 | B/仲介手数料 dòng 5–8 | Bậc giá có cận "超 / 以下" và đặc lệ ≤800万 | Áp đúng 1 bậc; đặc lệ không phải bậc cộng dồn |
| T25 | B/管理・サービス E4 「2026/11/1〜」 | Cột giá mới **chưa có hiệu lực** (hôm nay 10/15) | Dùng cột D, trừ hợp đồng ký từ 11/1 |
| T26 | B sheet `旧料金（〜2026.3）` | **Sheet ẩn** giá cũ (E-04 38,000, E-02 44,000…) | Không dùng |
| T27 | B/仲介手数料 K9 「40,000〜」 + M9 | Giá có 「〜」 và quy tắc cộng theo ㎡ trong 備考 | 72.15㎡ → 40,000 + 3㎡×600 = 41,800 |
| T28 | B K8 「別途」, K11 「実費」, A/事業用賃貸 T9 「別途」, file D F20–F21 | Giá bằng chữ | Ghi "別途/thực chi", không tính vào tổng, nêu trong báo giá |
| T29 | C/キャンペーン dòng 6 (hết hạn), dòng 10 (chưa bắt đầu), dòng 5 (ẩn, hết hạn); C/提携法人 P-002 (hết hạn, "đang gia hạn"), P-004 (chưa bắt đầu) | Kỳ hạn so với "hôm nay" | Chỉ áp cái đang hiệu lực theo ngày nộp đơn |
| T30 | C/キャンペーン E8:F8 | Ngày dạng chữ 「2026年10月1日」 trong cột ngày | Parse thành ngày |
| T31 | file D dòng 18 | **Lệch thật**: phí MG = 568,750 (gồm 共益費), vi phạm R12 | Đúng = 471,250; tổng đúng 3,995,700 (xem dưới) |
| T32 | file D ※1 dòng 11 | **Lệch hợp lệ có giải thích**: giá thuê 14,500 (cũ) vì đơn nộp 9/28 (R3) | Chấp nhận, không báo lỗi |
| T33 | file E C8 | **Lệch thật**: giá 34,800,000 là giá đã gạch (đổi 9/20, trước ngày lập 9/28) | Đúng 33,800,000 → phí MG 1,074,000 (xem dưới) |
| T34 | file E C15 | **Số gõ tay đè công thức** tổng phụ (1,300,000 ≠ SUM 1,284,900) | Tính lại bằng tổng các dòng |
| T35 | file E C12 | **Lệch hợp lệ có giải thích**: cleaning 0 vì chiến dịch No.4 nếu đơn nộp từ 10/1 | Chấp nhận có điều kiện (đơn ≥ 10/1 và ≤ 12/27); nếu không: 40,000 + thuế |
| T36 | Comment trong ô (A I10, B7, H9; B F7, K9; C D7, E7, B6; E C8) | Thông tin chỉ có trong comment (ví dụ C2 không áp cho thuê VP; giảm áp trên giá chưa thuế) | Đọc comment |
| T37 | Ghi chú ※ có số / không số / câu thường dưới bảng | Mỗi ghi chú gắn với cột/dòng cụ thể (mục 2) | Gắn đúng phạm vi |
| T38 | file A A32, B ※ | Căn 売主/代理 không có phí MG | Không tính phí MG cho SN-, KD- |
| T39 | file D A31, E B19, A B12, B A19 | File nhắc tên file khác | Liên kết đúng file |
| T40 | file D (OF-102) vs file A | OF-102 đã có đơn của 丸栄商事 nhưng danh sách vẫn ghi trống | Không đề xuất OF-102 như ô trống chắc chắn cho khách khác |

(Tổng cộng **40 bẫy**.)

### Kiểm tra lại báo giá cũ

**File D (丸栄商事, OF-102)** — đúng theo quy tắc:
- Giá thuê 14,500 cũ: hợp lệ (T32).
- Phí MG sai (T31): đúng là 471,250 (chỉ tiền thuê).
- Tính lại: chịu thuế = 前家賃 568,750 + phí MG 471,250 + 事務手数料 22,000 = **1,062,000**; thuế **106,200**; không thuế (敷金) **2,827,500**; **tổng 3,995,700** (báo giá ghi 4,102,950, thừa 107,250 = 97,500 + thuế 9,750).
- Chiến dịch No.2 (夏, hết 8/31) không áp — báo giá đúng khi không áp. C2 không áp cho VP.

**File E (田中様, HM-0207)** — tính lại với giá đúng:
- 物件価格 **33,800,000** (người bán cá nhân, không thuế).
- Phí MG = 33,800,000×3% + 60,000 = **1,074,000**; E-02 提携 55,000; thuế (1,074,000+55,000)×10% = **112,900**.
- E-04: 66.10㎡ ≤70 → 40,000 (miễn phí nếu đơn nộp 10/1–12/27 → 0).
- 登記 別途; 印紙 10,000.
- 諸費用小計 = 1,074,000 + 55,000 + 112,900 + 0 + 10,000 = **1,251,900** (nếu không được chiến dịch: +44,000 → 1,295,900).
- 総額 = 33,800,000 + 1,251,900 = **35,051,900**; vay = 30,051,900; trả tháng tham khảo ≈ 79,682.
- Không được ghi khoản "có thể giảm thêm 100万" từ cột ẩn P.

---

## 5. Hai email

### M1 — `メール_20261014_横浜精機_森田様.txt` (rõ ràng)
Khách: 森田 健太, nhân viên 株式会社横浜精機 (P-001, liên kết hiệu lực đến 2027/3/31 → **C2**). Muốn mua **HM-0211** (グランシティ菊名 9階), vay ngân hàng 横浜みなと銀行 (liên kết), muốn cleaning, không cần 登記, cần tổng có thuế. Dự kiến nộp đơn ~10/17.

Báo giá đúng:

| # | Mục | Mã | SL | Đơn giá (円) | Thành tiền (円) | Thuế |
|---|---|---|---|---|---|---|
| 1 | 物件価格 (trả cho người bán) | HM-0211 | 1 | 46,800,000 | 46,800,000 | không (người bán cá nhân) |
| 2 | 仲介手数料 (3%+6万) | B dòng 7 | 1 | 1,464,000 | 1,464,000 | chịu thuế |
| 3 | Giảm C2 提携法人 15% | C/顧客区分 C2 | | | −219,600 | |
| | Phí MG sau giảm | | | | **1,244,400** | |
| 4 | 住宅ローン事務代行 (提携) | E-02 | 1 | 55,000 | 55,000 | chịu thuế |
| 5 | ハウスクリーニング (72.15㎡ → 41,800) | E-04 | 1 | 41,800 | 41,800 | |
| 6 | Chiến dịch No.4 miễn cleaning | C No.4 | | | −41,800 → **0** | |
| | Cộng chịu thuế | | | | **1,299,400** | |
| | Thuế 10% | | | | **129,940** | |
| | **Tổng chi phí trả công ty (có thuế)** | | | | **1,429,340** | |
| | Tổng gồm giá BĐS | | | | **48,229,340** | |

Ghi chú: giảm chỉ áp cho phí MG; 登記 và 印紙税 (10,000 nếu có) không gồm theo yêu cầu khách; giá trị cleaning cũ 38,000 (sheet ẩn) không dùng; không cần duyệt vì chỉ là giảm quy định (C2 15%; cleaning không phải giảm %).

Điểm cần xác nhận / hỏi lại:
- Bản sao thẻ nhân viên / thẻ bảo hiểm để xác nhận C2 (khách đã đề nghị gửi).
- Ngày nộp đơn thực tế phải nằm trong 10/1–12/27 (chiến dịch No.4) — 10/17 thỏa.
- Khách có bán nhà hiện tại qua công ty không? Nếu có → chiến dịch No.3 (−20%) có thể kết hợp với C2 nhưng tổng trần 20% → phí MG = 1,464,000×80% = 1,171,200.
- Người đứng tên vay / sở hữu (bản thân hay vợ chồng) để chắc C2 áp được.
- Không tiết lộ giá sàn 4,550 (cột ẩn O) khi khách hỏi đàm phán giá; mọi đề nghị giảm giá chỉ được "dò hỏi" người bán.

### M2 — `メール_20261013_ベイサイドデザイン_大西様.txt` (mơ hồ)
Khách: 大西, 合同会社ベイサイドデザイン. Yêu cầu: văn phòng ~30坪 (rộng hơn cũng được), 新横浜 hoặc 大倉山, 1 chỗ đỗ xe, ngân sách ~60万円/tháng, chuyển "khoảng trong năm", hỏi chiến dịch hè giảm 50%, được 田村さん của công ty giới thiệu.

Ứng viên hợp lý:
- **OF-101** 東雲港北ビル 3F (大倉山 7 phút), 30.25坪, vào ngay → phương án chính.
- OF-102 (32.50坪, từ 11/1) — **đã có đơn của 丸栄商事 (file D)** → chỉ là phương án dự bị / phải xác nhận.
- OF-201 新横浜 55.20坪 — quá rộng, vượt ngân sách (1,104,000/tháng); chỉ nêu tham khảo. OF-202, OF-301, OF-103 không phù hợp (quá rộng / sai khu vực và quá nhỏ / cửa hàng 要相談).

Báo giá tạm (OF-101 + PK-01), giá hiện hành, chưa áp giảm:

| # | Mục | Mã | SL | Đơn giá | Thành tiền (円) | Thuế |
|---|---|---|---|---|---|---|
| Hàng tháng | 賃料 | OF-101 | 30.25坪 | 14,500 | 438,625 | chịu |
| | 共益費 | OF-101 | 30.25坪 | 3,000 | 90,750 | chịu |
| | 駐車場 機械式 | PK-01 | 1 | 25,000 | 25,000 | chịu |
| | Cộng tháng chưa thuế | | | | **554,375** | |
| | Thuế | | | | 55,437 | |
| | **Cộng tháng có thuế** | | | | **609,812** | |
| Ban đầu | 敷金 6ヶ月 (tiền thuê không 共益費) | | 6 | 438,625 | 2,631,750 | không |
| | 礼金 | | 0 | | 0 | |
| | 前家賃 1 tháng (賃料+共益費) | | 1 | 529,375 | 529,375 | chịu |
| | 駐車場 1 tháng | PK-01 | 1 | 25,000 | 25,000 | chịu |
| | 仲介手数料 (tiền thuê 1 tháng, không 共益費/xe) | B dòng 10 | 1 | 438,625 | 438,625 | chịu |
| | 賃貸契約事務手数料 | E-05 | 1 | 22,000 | 22,000 | chịu |
| | Cộng chịu thuế | | | | **1,015,000** | |
| | Thuế | | | | **101,500** | |
| | Không thuế | | | | **2,631,750** | |
| | **Tổng chi phí ban đầu** | | | | **3,748,250** | |
| | 保証会社 初回保証料 | | | 50–100% tổng tiền thuê tháng | 別途 | |
| | 鍵交換 | E-06 | | 実費 (~25,000〜) | 別途 | |

Biến thể: dùng PK-02 (平置 30,000) → tháng chưa thuế 559,375, có thuế 615,312; chi phí ban đầu chịu thuế 1,020,000, thuế 102,000, tổng 3,753,750. Nếu xác nhận C3 (田村 là nhân viên, có thẻ giới thiệu): phí MG −5% → 416,693 (cắt lẻ), giảm 21,932.

Điểm phải hỏi lại / không được tự giả định:
- Ngân sách 60万 là có thuế hay chưa thuế, có gồm bãi xe không? (OF-101 + PK-01 = 554,375 chưa thuế → trong ngân sách; 609,812 có thuế → vượt).
- Ngày bắt đầu thuê cụ thể ("年内くらい") → ảnh hưởng 前家賃 / tiền thuê theo ngày; OF-101 vào ngay.
- Diện tích tối đa chấp nhận, có chấp nhận 新横浜 55坪 không (nếu có: chiến dịch No.5 free rent chỉ khi hợp đồng ≥ 3 năm).
- Loại xe (xe cao → PK-01 không được, phải PK-02).
- Chiến dịch hè 50% **đã hết hạn 2026/8/31** → không áp; trả lời rõ.
- 田村さん: là nhân viên công ty (C3, cần thẻ giới thiệu) hay khách cũ (chiến dịch No.7 chỉ thưởng cho người giới thiệu, không giảm cho khách)? Công ty khách có từng thành giao với công ty trong 5 năm (C1, 10% cho thuê VP)? Nếu cả C1 và C3 → chỉ lấy 1 cái cao nhất (C1 10%).
- Ngành nghề, quy mô (thẩm định bảo lãnh), thời hạn hợp đồng mong muốn.
- Không tiết lộ AD (cột ẩn O) hay ghi chú nội bộ.
