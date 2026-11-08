# UI/UX: Generic AI Business Support Agent (vòng 1)

## 1. Luồng màn hình

**A, người dùng nghiệp vụ (sales, quầy):**
`Trang chủ` (ô nhập tự do + danh sách quy trình đã publish, kèm hồ sơ Draft đang dở) → `Chat + Panel hồ sơ` → `Kiểm tra cuối` (bảng tóm tắt + checklist xuất) → `Hoàn tất` (xuất Excel/JSON, chuyển 営業支援センター/người phụ trách).
Nếu router chọn quy trình, hệ thống nói rõ: 「顔認証 見積依頼 として受付けます [変更]」. Người dùng luôn đổi được.

**B, admin nghiệp vụ:**
`Danh sách quy trình` (version, trạng thái Draft/Published) → `Upload` (kéo thả nhiều file) → `Phân loại` (AI gợi ý mỗi file/sheet là Master / Rule / Knowledge / Mẫu hồ sơ, admin đổi bằng dropdown) → `Review` (4 tab: Trường hồ sơ, Master, Rule, Knowledge) → `Chat thử` → `Publish` (xem diff so với version trước, ghi chú, publish).

## 2. Màn chat của A

```
┌──────────── Chat ────────────┬──── 見積依頼 EST-2026-001 [Draft] ────┐
│ Sales: Aプランで2拠点…        │ 進捗 ███████░░░ 7/11 必須             │
│ AI: 各拠点の端末台数は?       │ 顧客名   ABC株式会社        ✓         │
│  [東京2/大阪1] [その他]       │ 見積希望日  ── 未入力 ──    !         │
│ Sales: 東京3台                │ 導入希望日  「未定」(確認待ち) ?        │
│ AI: ⚠R001 Aプランは1拠点最大2台│ ▼拠点別構成                           │
│  [2台に変更][Bプラン検討]     │  東京本社 端末3 ⚠R001  LAN✓ PoE ?      │
│  [担当者に相談]               │  大阪支社 端末1 ✓      LAN✓ PoE✓      │
│                               │ ▼概算 初期 ¥285,000 ⓘ / 月額 ¥24,000 ⓘ │
│ [入力…]              [送信]   │ [Draft保存] [確認へ](無効: 残り4件)   │
└───────────────────────────────┴───────────────────────────────────────┘
```

- **Panel hồ sơ luôn hiện** bên phải (trên mobile là tab). Cấu trúc theo schema của quy trình: nhóm lặp (拠点) hiển thị thành bảng con. Câu hỏi không hardcode, panel tự render từ cấu hình.
- **4 trạng thái trường**, mỗi trạng thái có icon và màu riêng, không chỉ dựa vào màu: ✓ đã có / ! thiếu (bắt buộc) / ? "chưa biết", người dùng chủ động nói chưa rõ, lưu được ở Draft nhưng chặn xác nhận / ⚠ vi phạm rule.
- **Vi phạm rule**: badge mã rule. Bấm vào thì thấy nội dung rule, giá trị đang vi phạm, nguồn rule (file/trang) và các cách sửa. AI không tự sửa giá trị, chỉ đưa lựa chọn.
- **Giá ⓘ**: popover hiện công thức `端末 3台 × ¥60,000 (商品マスタ.xlsx / Sheet「価格」/ C5)` cho từng dòng. Bấm vào mở bản gốc, ô nguồn được highlight. Giá luôn do code tính, chat chỉ trích lại.
- **Mỗi giá trị có nguồn**: "từ chat lúc 10:32" (bấm để nhảy đến tin nhắn) hoặc "từ file khách gửi".
- **Sửa trực tiếp trên panel: CÓ.** Click vào ô để sửa, dùng dropdown với các trường enum/master. Sau khi sửa, hệ thống chạy lại rule ngay và chat ghi một dòng hệ thống "田中さんが端末台数を2に変更". Chat và panel dùng chung một state, không lệch nhau.
- **Xác nhận**: nút `確認へ` chỉ bật khi đủ 4 điều kiện xuất (đủ bắt buộc, không còn ⚠, giá có nguồn, không còn ? ở trường bắt buộc). Khi nút bị khóa, rê chuột vào sẽ thấy lý do. Màn kiểm tra cuối hiển thị toàn bộ hồ sơ ở chế độ chỉ đọc, kèm checkbox 「内容を確認しました」. Sau khi xác nhận, trạng thái đổi sang `確認済み` và gắn hash. Nếu sửa lại thì tự quay về Draft.
- **Xuất**: Excel (đúng mẫu, có công thức) và JSON. Draft vẫn xuất được nhưng có watermark 「下書き」.

## 3. Màn của B: review kết quả AI đọc tài liệu

```
┌── Bản gốc ─────────────────┬── AI trích ra (tab: Master) ──────────────┐
│ 価格表.xlsx ▸Sheet「価格」  │ 商品コード 商品名     単価    単位  tin cậy │
│  [ô C5 được tô viền]       │ FACE-001  顔認証端末 60,000  台    ●      │
│ scan.pdf p.2 [khung bbox]  │ INSTALL-001 設置作業 15,000? 台   ◐ !    │
│                            │ [✓Chấp nhận] [✎Sửa] [✗Bỏ]  Còn 3 chỗ cần xem│
└────────────────────────────┴───────────────────────────────────────────┘
```

- **So sánh cạnh bản gốc**: chọn một dòng hay một ô bên phải thì bên trái cuộn tới đúng sheet/ô (Excel) hoặc trang + khung bbox (PDF scan/ảnh).
- **Đánh dấu chỗ AI không chắc**: dùng 3 mức ● ◐ ○. Hàng đợi "Cần xem" gom các ô OCR mờ, merge cell khó, công thức không đọc được và giá trị lệch nhau giữa 2 file. Nút "Đi tới chỗ tiếp theo" giúp admin chỉ cần soát chỗ nghi ngờ thay vì đọc hết.
- **Sửa tay**: sửa ngay trong bảng. Ô đã sửa có dấu "người sửa" và giữ giá trị AI cũ để so lại.
- **Rule**: mỗi rule là một thẻ gồm câu gốc trích nguyên văn, cách hệ thống hiểu viết lại bằng lời đơn giản (「プラン=A のとき、拠点ごとの端末台数 ≤ 2。違反ならエラー」) và ví dụ đạt/không đạt. Admin **thêm rule bằng lời** → AI chuyển thành thẻ như trên. Rule chỉ có hiệu lực khi admin bấm "Đúng ý tôi".
- **Trường hồ sơ**: danh sách trường gồm tên, kiểu, bắt buộc / bắt buộc khi, nhóm lặp. Admin sắp xếp bằng kéo thả và có xem trước panel như người dùng A sẽ thấy.
- **Knowledge**: danh sách đoạn văn kèm nguồn trang. Admin chỉ cần bật/tắt, không phải sửa.
- **Chat thử**: dùng lại đúng màn A trong sandbox, có thêm cột "vì sao" (rule/trường nào kích hoạt câu hỏi). Có nút "Lưu thành ca test" để chạy lại sau mỗi lần sửa.
- **Publish**: bị chặn khi còn mục chưa review trong hàng "Cần xem". Trước khi publish, hiện diff so với version cũ (+2 sản phẩm, đổi giá X, thêm R007).

## 4. Nguyên tắc tạo lòng tin

1. **Mọi con số đều có nguồn**: chat / file + sheet + ô / trang. Số không có nguồn thì không được hiện như số chắc chắn.
2. **AI đề xuất, người quyết**: AI không tự sửa giá trị, không tự bỏ qua rule, không tự xác nhận và không tự publish. Mọi thay đổi trạng thái đều do người bấm.
3. **Nói rõ khi không chắc**: "chưa biết" và "AI không chắc" là trạng thái có trong UI, không bị giấu đi.
4. **Phân biệt rõ Draft và Đã xác nhận** ở mọi nơi (header, file xuất, watermark).
5. **Luôn có đường thoát sang người**: nút 「担当者に相談」 cố định trên màn chat, gửi kèm hồ sơ hiện tại cùng tóm tắt điểm vướng. Khi AI lặp lại câu hỏi 2 lần hoặc gặp ngoại lệ, AI chủ động gợi ý dùng nút này.
6. **Ngôn ngữ nghiệp vụ, không ngôn ngữ kỹ thuật**: không hiện JSON hay regex cho người dùng A/B (JSON chỉ có ở file xuất).
7. Giọng điệu lịch sự kiểu Nhật (敬語), ngắn gọn, mỗi lượt chỉ hỏi một ý và có nút lựa chọn sẵn.

## 5. KHÔNG làm trong PoC

- Không làm designer workflow kéo thả hay sơ đồ nhánh. Cấu hình chỉ là danh sách trường + bảng + thẻ rule.
- Không làm phân quyền nhiều tầng, luồng phê duyệt nhiều cấp, thông báo hay email. Chỉ có 2 vai trò A/B.
- Không làm trình soạn mẫu Excel. Dùng 1 template có sẵn cho mỗi quy trình.
- Không dựng lại Excel đầy đủ trong viewer (chỉ cần lưới đơn giản + highlight ô). PDF hiển thị bằng ảnh trang + bbox.
- Không làm streaming/animation cầu kỳ, dark mode, mobile hoàn chỉnh, đa ngôn ngữ (chỉ cần tiếng Nhật, nhãn phụ tiếng Việt khi demo).
- Không làm so sánh version chi tiết hay rollback UI. Chỉ cần diff tóm tắt + danh sách version.
- Không cho AI tự sinh form hay layout mới lúc chạy. Panel render từ schema cố định.
