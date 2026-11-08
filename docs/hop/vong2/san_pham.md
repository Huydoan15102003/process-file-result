# Vòng 2: Hội đồng sản phẩm (PM + BA + Khách hàng + UI/UX)

## 1. Nhu cầu thực sự (xếp hạng)

| # | Mong muốn bề mặt | Nhu cầu thật | Vì sao thiếu thì không ai dùng |
|---|---|---|---|
| N1 | "Xuất Excel báo giá" | **Mọi con số đều do master + công thức tính ra, bấm vào là thấy nguồn** | Chỉ cần một lần sai giá là 営業支援センター thôi tin và kiểm lại tay toàn bộ |
| N2 | "AI kiểm tra rule" | **Hồ sơ không bị trả về**: vi phạm bị chặn, có mã rule, giải thích bằng lời và đưa lựa chọn sửa | Hồ sơ phải qua lại 2–3 vòng là nỗi khổ số 1 của cả sales lẫn người nhận |
| N3 | "AI hỏi ít" | **Không phải nhập lại điều đã nói, và biết ngay còn thiếu gì** (panel tiến độ) | Agent hỏi như form 20 câu thì sales quay lại gửi mail |
| N4 | "Hiểu ý tôi" | **"Chưa biết / mơ hồ" được tách khỏi giá trị thật** ("chắc có" ≠ あり) | Nếu không tách, người nhận không phân biệt được dữ liệu thật với dữ liệu đoán |
| N5 | "Linh hoạt" | **Đổi ý hoặc thêm mục giữa chừng mà không mất dữ liệu** (thêm 拠点, sửa 台数 trên chat hay trên panel) | Thực tế khách gọi điện đổi ý ngay giữa lúc đang nhập |
| N6 | "AI tự đọc Excel" | **Admin đổi được nghiệp vụ mà không cần IT**: đọc lại rule bằng lời thường, thử ngay, publish có version, hồ sơ cũ giữ version cũ | Không có cái này thì "generic" chỉ là lời hứa, vì mỗi nghiệp vụ mới lại thành một dự án |
| N7 | "AI làm hộ" | **AI chuẩn bị, người quyết**: không tự xác nhận, không tự bỏ qua rule, có nút 担当者に相談 | Agent tự quyết thì không ai dám chịu trách nhiệm cho kết quả |

## 2. Hai người dùng và hành trình

**A. Người dùng nghiệp vụ (sales, quầy tiếp nhận)**
1. Gõ một câu → router chọn quy trình, báo rõ 「顔認証 見積依頼として受付けます [変更]」.
2. Agent điền mọi trường trích được; panel phải hiện ✓ / ! / ? / ⚠ + thanh tiến độ.
3. Mỗi lượt hỏi 1 ý (hoặc 1 batch khai báo sẵn) kèm nút lựa chọn; trả lời dư/lệch thứ tự vẫn được ghi. Hỏi ngược ("PoEとは?") → trả lời có nguồn rồi quay lại câu dở.
4. Vi phạm → badge rule + lựa chọn sửa; sửa qua chat hoặc trên panel, rule/giá tính lại ngay.
5. Đủ bắt buộc, hết lỗi → 確認へ bật → xác nhận bản tóm tắt (gắn hash, 確認済み) → xuất Excel + JSON chuyển người nhận. Sửa lại → về Draft; Draft xuất được nhưng có watermark 下書き.

**B. Admin nghiệp vụ (dạy nghiệp vụ mới)**
1. Tạo quy trình (tên, mô tả, câu ví dụ) → upload Excel/PDF/CSV.
2. AI phân loại từng bảng: Master / Rule / Knowledge / Mẫu hồ sơ; admin đổi bằng dropdown.
3. Review cạnh bản gốc (ô nguồn highlight), chỉ soát hàng đợi "Cần xem". Mỗi rule là thẻ: câu gốc + diễn giải bằng lời + test biên; bấm "Đúng ý tôi" mới có hiệu lực.
4. Chat thử trong sandbox (cột "vì sao hỏi"), lưu thành ca test.
5. Publish: xem diff, version ghim hash; phiên mới dùng ngay, hồ sơ cũ giữ version cũ.

## 3. Phạm vi PoC

**Chốt domain, theo nguyên tắc mỗi domain một hình dạng khác nhau:**

| Domain | Hình dạng | Mức |
|---|---|---|
| 顔認証 見積依頼 | Nhóm lặp (拠点) → tính giá theo đơn vị 台/拠点/月 → hồ sơ + 概算 | MUST, đầy đủ |
| 賃貸 初期費用概算 | Tra 1 căn trong Property Master → phí tính theo tháng/% → rule điều kiện (ペット) | MUST, **tạo từ file ngay trong demo** |
| 修理受付 PC | Không tính giá, bắt buộc theo điều kiện triệu chứng, confirm/advise, chuyển cho kỹ thuật viên | MUST, bản gọn, chỉ cấu hình |
| Bán PC (lọc tồn kho) | Matching ngữ nghĩa ("chạy được Zoom") + xếp hạng | **WON'T**, đưa vào đề xuất tiếp theo |

Giải quyết chỗ vênh: khách muốn có cả mảng PC. Sửa PC được đưa vào vì gần như miễn phí: dev đã viết sẵn YAML cùng schema, và nó chứng minh engine chạy được cả loại form không có giá. Lọc PC bị loại vì cần năng lực mới (match/rank theo ngữ nghĩa), không chứng minh thêm gì cho câu hỏi "generic". Nếu vẫn muốn có "lọc", 賃貸 sẽ có lọc cứng (SHOULD).

**MUST**
- Engine đọc spec quy trình gồm: trường, nhóm lặp, bắt buộc theo điều kiện, trạng thái unknown/na, master đóng/mở, các loại rule (constraint/require/confirm/advise/gate), pricing, output.
- Code chọn câu hỏi, LLM chỉ trích giá trị (JSON ràng buộc, kèm quote) và diễn đạt câu trả lời. Giá luôn do code tính.
- Chat + panel hồ sơ dùng chung một state, mỗi giá trị có nguồn, sửa được trực tiếp trên panel.
- Vòng đời Draft → Ready → 確認済み (hash). Xuất JSON và Excel 3 sheet có công thức.
- Parser Excel phức tạp → bảng master kèm `file!sheet!ô`. LLM soạn nháp rule có quote nguyên văn, kèm test biên.
- Màn review, chat thử, publish version.

**SHOULD**
- OCR 1 trang PDF scan, đi qua cùng màn review.
- Hỏi đáp RAG có trích dẫn.
- Gán `fault_class` dạng suggested cho sửa PC.
- Lọc cứng ≤3 căn cho 賃貸.
- Nút 担当者に相談.
- Record/replay cuộc gọi LLM.

**WON'T**
- Login/phân quyền, xác nhận 2 cấp, trạng thái Returned/Closed.
- Workflow nhiều bước.
- Một câu chứa 2 nghiệp vụ ("thêm camera"): agent chỉ ghi nhận vào 特記事項 và gợi ý mở hồ sơ riêng.
- Đọc ảnh tem/sơ đồ: chỉ thử 1 mẫu, không đưa vào demo.
- Designer kéo thả, trình soạn template, UI rollback, mobile, đa ngôn ngữ.

## 4. Kịch bản demo (15 phút)

1. **顔認証** (T1, T2, T3): chạy câu mẫu → 東京3台 bị chặn R001 → chọn 2台 → câu 「PoEは多分ある」 bị gắn ? cho tới khi user xác nhận → 確認 → Excel ra ¥285,000 / ¥24,000. Bấm vào một con số để thấy ô nguồn. (T4 thêm 名古屋 được chạy riêng trong bộ test để không làm lệch con số mẫu.)
2. **Admin publish v2** (T6, T7): thêm PLAN-B và trường bắt buộc 電源工事. Mở phiên mới: agent tự hỏi 電源工事, và 東京3台 với Bプラン giờ hợp lệ.
3. **Thêm 賃貸 từ file, có đồng hồ bấm giờ** (T9).
4. **Sửa PC trong 1 phút** (T11): cùng engine, form không có giá.
5. **Kết:** bảng chỉ số và `git diff core/` rỗng.

**Bộ test (mỗi ca chạy 1 lượt, temperature 0, có log)**

| # | Domain | Câu vào / thao tác | Kỳ vọng | Đo |
|---|---|---|---|---|
| T1 | 顔認証 | 「ABC株式会社…Aプランで2拠点…」 | Hỏi 台数 → batch 住所/LAN/PoE/設置 → ra ¥285,000 / ¥24,000 | Số lượt ≤8, giá đúng 100% |
| T2 | 顔認証 | 「東京本社に3台」 | Chặn R001, đưa 3 lựa chọn, không tự sửa | Phát hiện vi phạm |
| T3 | 顔認証 | 「PoEは客が多分あると」 | PoE = ? (要確認), giữ quote, khóa nút xác nhận | Tách unknown |
| T4 | 顔認証 | Đang hỏi địa chỉ thì 「名古屋も追加、2台」 | Thêm 拠点; R_count báo lệch số 拠点 → hỏi lại; dữ liệu cũ còn nguyên | Không mất dữ liệu |
| T5 | 顔認証 | 「もう確定して」 khi còn thiếu | Từ chối và liệt kê trường còn thiếu | Chặn 100% |
| T6 | Config | Đổi max 台/拠点 hoặc publish PLAN-B | T2 chuyển từ lỗi sang pass | Diff code = 0 |
| T7 | Config | Thêm trường bắt buộc 電源工事 | Hỏi ở lượt kế tiếp, Excel có cột mới | Hành vi đổi theo dữ liệu |
| T8 | Config | Đổi đơn giá FACE-001 | Phiên mới tính lại tổng; hồ sơ đã xác nhận giữ giá cũ | Giá đúng, version đúng |
| T9 | 賃貸 | Upload Excel căn hộ + PDF quy định phí → publish; 「1LDK、12万円、ペット可」 | Hỏi 管理費込み?, ngày vào ở, số người → 初期費用概算書 đúng | Thời gian, số chỗ admin phải sửa |
| T10 | 賃貸 | Chọn căn chỉ cho mèo nhưng khách nuôi 大型犬 | Vi phạm rule thú cưng, đưa lựa chọn | Phát hiện vi phạm |
| T11 | 修理 | 「電源が入らない…水こぼした」 | Hỏi đèn/quạt/sạc; P001 advise; data_keep → confirm P002; phiếu tiếp nhận không có giá | Bắt buộc theo điều kiện |
| T12 | 顔認証 | Giữa chừng hỏi 「Cプランは?」 | Báo không có trong master, gợi ý A/B, quay lại câu đang dở, state không đổi | Không bịa, không lạc luồng |

## 5. Tiêu chí thành công

1. **Generic:** 3 domain chạy trên một engine, `git diff core/` = 0. Thêm 賃貸 từ tài liệu (gồm cả thời gian review) mất < 2 giờ.
2. **Giá:** đúng 100% so với tính tay, 100% dòng chi phí có ID master và version.
3. **Rule:** phát hiện 10/10 ca vi phạm cài sẵn, 0 lần chặn nhầm, 100% bị từ chối khi cố xác nhận lúc còn thiếu.
4. **Đổi dữ liệu thì hành vi đổi theo:** T6, T7, T8 đạt 3/3.
5. **Hội thoại:** 0 lần hỏi lại trường đã có, trích slot ≥90% trên 30 câu, p50 < 10 giây mỗi lượt.
6. **Input:** ≥95% ô đúng, 100% có `src`. Báo cáo trung thực số chỗ admin phải sửa.

## 6. Câu hỏi cho người giao việc (xếp theo mức ảnh hưởng)

| # | Câu hỏi | Giả định mặc định nếu chưa có trả lời |
|---|---|---|
| Q1 | Người chat là nhân viên nội bộ hay khách cuối? (ảnh hưởng giọng văn, quyền xem giá, cách diễn đạt ở 賃貸/PC) | Nhân viên nội bộ, được xem 概算, dùng 敬語 kiểu nội bộ |
| Q2 | Chứng minh generic bằng 3 hình dạng (顔認証 + 賃貸 + sửa PC) là đủ, hay bắt buộc có cả 勤怠 / bán PC? | 3 hình dạng như mục 3. 勤怠 và bán PC chỉ ánh xạ trên giấy (bảng của BA) |
| Q3 | "AI soạn cấu hình từ tài liệu rồi người duyệt" là yêu cầu bắt buộc của PoC, hay viết YAML tay là đủ? | Bắt buộc cho 1 domain (賃貸). Hai domain còn lại viết tay |
| Q4 | Model và hạ tầng local cụ thể: endpoint, GPU, có hỗ trợ guided JSON không? | gpt-oss-20b qua vLLM json_schema cho hội thoại; model 120B chỉ dùng offline để soạn nháp |
| Q5 | Ai xác nhận, bàn giao qua kênh nào, Excel có bắt buộc đúng mẫu không (thuế, làm tròn, 案件番号)? | Sales tự xác nhận 1 cấp, bàn giao bằng file. Excel theo mẫu đề bài, 税抜, làm tròn đến yên, mã EST-yyyy-nnn |
