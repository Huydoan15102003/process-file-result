# Vòng 1 — Tiếng nói Khách hàng / Người dùng nghiệp vụ

## 1. 田中 — 営業 (顔認証/PBX/camera)
- **Khổ:** "Tôi bán hàng, không phải kỹ sư. PoE là gì tôi phải Google. Gửi 見積依頼 xong bị trả về 3 lần vì thiếu LAN, thiếu địa chỉ, khách thì chờ."
- **Muốn:** (1) gõ một câu như đang nhắn đồng nghiệp, agent tự hỏi phần còn thiếu, mỗi lần 1–2 câu, có lựa chọn sẵn; (2) giải thích ngắn thuật ngữ khi tôi hỏi "PoE là gì?"; (3) nói ngay "3 台 ở 東京 vượt Aプラン" kèm cách sửa (đổi plan / tách 拠点); (4) xem trước 概算 để nói miệng với khách.
- **Không dùng nếu:** hỏi 20 câu như form, hỏi lại điều tôi đã nói, hoặc tự bịa giá.
- **Tình huống khó:** đang ở bước địa chỉ thì khách gọi "thêm 名古屋 và camera 4 台 nữa". Một yêu cầu, hai sản phẩm, thêm 拠点 — không được mất phần đã nhập.

## 2. 営業支援センター — người nhận 見積依頼
- **Khổ:** "Hồ sơ đến thiếu 導入希望日, PoE ghi 'chắc có', cấu hình sai rule. Mỗi hồ sơ hỏi lại 2–3 vòng qua mail."
- **Muốn:** (1) hồ sơ đúng format cố định, trường nào 'chưa biết/chưa xác nhận' phải đánh dấu rõ, không trộn với giá trị thật; (2) mỗi đơn giá ghi nguồn (商品コード, bảng giá version nào); (3) danh sách rule đã check + rule nào đang vi phạm/bị override, ai override, lý do; (4) xem lịch sử hội thoại khi cần.
- **Không tin nếu:** agent tự "xác nhận" thay sales, hoặc giá lệch master mà không thấy công thức.
- **Tình huống khó:** sales trả lời "PoE: khách nói chắc có" — là あり hay 要確認? Agent phải giữ nguyên câu gốc và gắn cờ, không tự quy về あり.

## 3. Sales phần mềm 勤怠 (250 người, 3 拠点)
- **Khổ:** "Nhu cầu nằm rải rác trong biên bản họp, Excel khách gửi, email. Phân loại tính năng có sẵn / cần customize mất cả buổi."
- **Muốn:** (1) upload biên bản + Excel danh sách nhân viên/ca của khách → agent rút ra yêu cầu; (2) đối chiếu Feature Master: có sẵn / không hỗ trợ / cần hỏi Dev (GAP list); (3) tính license theo số người, setup, tích hợp — phần customize để "要見積 (Dev)" chứ không đoán effort; (4) so sánh khi khách đổi từ 250 → 300 người.
- **Không tin nếu:** agent tự kết luận "làm được, 5 人日".
- **Tình huống khó:** khách nói "ca đêm theo luật riêng của công ty" — không có trong master. Agent phải ghi là GAP chưa xác định, không ép vào tính năng gần giống.

## 4. Môi giới 賃貸
- **Khổ:** "Khách nói '12万' nhưng không rõ có gồm 管理費 không. Lọc căn trên 3 hệ thống, tính 初期費用 bằng tay, sai 敷金/礼金 là mất uy tín."
- **Muốn:** (1) lọc Property Master theo khu vực, 1LDK, ペット可, ngân sách (tự hỏi có gồm 管理費 không); (2) tính 初期費用 theo từng căn (敷金, 礼金, 仲介手数料, 保証会社…); (3) nói rõ căn nào loại vì điều kiện gì; (4) gợi ý nới điều kiện khi 0 kết quả.
- **Không tin nếu:** giới thiệu căn đã hết, hoặc 仲介手数料 sai quy định.
- **Tình huống khó:** khách gửi ảnh chụp tờ チラシ một căn bên khác và hỏi "căn giống thế này". Ảnh mờ, điều kiện mâu thuẫn (ngân sách 12万 nhưng muốn 港区 + ペット大型犬).

## 5. Quầy sửa PC cũ
- **Khổ:** "Khách chỉ nói 'không lên nguồn'. Hay quên hỏi có vào nước không, dữ liệu cần giữ không — sau đó tranh chấp."
- **Muốn:** (1) checklist hỏi theo triệu chứng (đèn, quạt, sạc khác, rơi/nước); (2) phân loại lỗi sơ bộ từ Knowledge kèm nguồn, nói rõ "chỉ là dự đoán"; (3) phiếu tiếp nhận có mục 'dữ liệu cần bảo toàn' và đồng ý của khách; (4) báo giá chỉ sau khi kỹ thuật viên chẩn đoán.
- **Không dùng nếu:** agent nói với khách "chắc hỏng mainboard, 3万円".
- **Tình huống khó:** khách không biết model, chỉ gửi ảnh tem đáy máy; giữa chừng nhớ ra "hình như con tôi làm đổ nước".

## 6. Admin nghiệp vụ (không biết code)
- **Khổ:** "Bảng giá Excel 6 sheet, merge cell, ghi chú '※大阪は別途' trong ô. Đổi giá là phải nhờ IT."
- **Muốn:** (1) upload Excel/PDF/quy định → agent đề xuất bản nháp: bảng master, trường cần hỏi, rule — tôi chỉ sửa và duyệt; (2) xem mỗi dòng master lấy từ sheet/ô nào; (3) báo lỗi rõ ("dòng 14 thiếu đơn giá") thay vì nuốt im; (4) thử ngay bằng một câu chat, rồi publish có version, rollback được.
- **Không tin nếu:** sửa bảng giá mà hồ sơ cũ bị đổi giá theo, hoặc rule do AI "hiểu" mà tôi không đọc lại được bằng lời thường.
- **Tình huống khó:** quy định viết "設置は原則必要。ただし既設端末の入替は不要" — điều kiện có ngoại lệ; hai file giá khác nhau cho cùng 商品コード.

---

## Nhu cầu chung (lặp lại ở mọi vai)
1. **Nói tự nhiên, hỏi ít và đúng chỗ:** chỉ hỏi cái còn thiếu, 1–2 câu/lần, có lựa chọn, không hỏi lại điều đã biết.
2. **Đổi ý giữa chừng không mất dữ liệu:** sửa/thêm/xóa một mục mà giữ phần còn lại.
3. **Nhiều mục lặp trong một yêu cầu:** nhiều 拠点, nhiều sản phẩm, nhiều căn, nhiều triệu chứng.
4. **Trạng thái "chưa biết / chưa xác nhận / giá trị gốc mơ hồ"** tách biệt với giá trị đã xác nhận.
5. **Phát hiện vi phạm rule + giải thích bằng lời + gợi ý cách sửa;** không tự bỏ qua; override phải có người và lý do.
6. **Giá/số do bảng master + công thức, có nguồn;** AI không bịa giá.
7. **Nhận file/ảnh của khách** (Excel, ảnh tem, チラシ, biên bản) và trích xuất có nguồn, cho người xác nhận.
8. **Đầu ra có cấu trúc cố định** cho người nhận (見積依頼書, 初期費用概算書, phiếu tiếp nhận), Draft ≠ đã xác nhận.
9. **Ranh giới thẩm quyền rõ:** AI chuẩn bị, người quyết (giá chính thức, effort Dev, chẩn đoán, thẩm định).
10. **Truy vết:** rule đã check, nguồn tài liệu, lịch sử hội thoại, version master đã dùng.
11. **Admin tự cấu hình từ tài liệu thật, không code,** thử ngay, publish có version, hồ sơ cũ giữ version cũ.

## Khác nhau thật giữa các domain (engine phải chịu được)
1. **Kiểu đầu ra nghiệp vụ:** *cấu hình → tính giá* (顔認証, 勤怠) vs *lọc/xếp hạng danh sách* (bất động sản, PC bán) vs *chẩn đoán/phân loại → chuyển người* (sửa PC, không tính giá ngay).
2. **Kiểu dữ liệu master:** catalogue giá ổn định vs tồn kho/căn thay đổi từng ngày (có trạng thái còn/hết) vs Knowledge triệu chứng (RAG, không phải bảng).
3. **Cấu trúc thông tin:** phẳng (sửa PC) vs nhóm lặp lồng nhau (拠点 × sản phẩm × thiết bị) vs danh sách yêu cầu tự do cần phân loại GAP (勤怠).
4. **Cách tính:** đơn giá × số lượng theo đơn vị khác nhau (台/拠点/月/người) vs công thức theo % hoặc tháng tiền thuê (仲介手数料, 敷金 n ヶ月) vs "要見積" không tính được.
5. **Mức độ hội thoại và bước sau:** một lần tạo hồ sơ (見積依頼) vs nhiều bước có trạng thái kéo dài (tiếp nhận → chẩn đoán → báo giá → đồng ý sửa).
