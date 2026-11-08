# BA – Vòng 1: Metamodel nghiệp vụ, rule, biên hội thoại, vòng đời, nghiệm thu

## 1. Metamodel của một quy trình (12 khái niệm)

| # | Khái niệm | Nội dung |
|---|---|---|
| K1 | **Process** | id, mô tả + câu ví dụ (để router chọn), version, người nhận bàn giao |
| K2 | **Section / Field** | trường có kiểu: text, number, money, date, enum, bool, address, ref(master), file |
| K3 | **Nhóm lặp** | danh sách bản ghi con (拠点, thiết bị, người ở), có min/max số dòng |
| K4 | **Trạng thái giá trị** | empty / unknown („không biết") / extracted (chưa xác nhận) / confirmed; kèm nguồn: lượt chat, ô file, dòng master |
| K5 | **Master** | bảng tra cứu, có cờ *đóng* (chỉ nhận giá trị có trong bảng) hoặc *mở* |
| K6 | **Rule** | loại (mục 2), mức độ error/warning/info, thông điệp, ID |
| K7 | **Calculation** | trường dẫn xuất + dòng chi phí = số lượng × đơn giá master |
| K8 | **Knowledge** | tài liệu RAG để giải thích, phân loại, gợi ý (luôn kèm trích dẫn) |
| K9 | **Match** | lọc/xếp hạng master theo tiêu chí → danh sách đề xuất |
| K10 | **Human-gate** | trường hoặc kết luận chỉ người có thẩm quyền được điền (giá thẩm định, effort, chẩn đoán) |
| K11 | **Output template** | JSON + các sheet Excel (header, bảng lặp, bảng chi phí, chú thích) |
| K12 | **Lifecycle** | trạng thái hồ sơ + điều kiện chuyển (mục 4) |

### Bảng ánh xạ 6 quy trình

| Khái niệm | 顔認証 見積依頼 | 勤怠 概算 | Mua BĐS | Thuê + 初期費用 | Bán PC cũ | Tiếp nhận sửa PC |
|---|---|---|---|---|---|---|
| Nhóm lặp | 拠点 (tên, địa chỉ, 台数, LAN, PoE, 設置) | 拠点 (số NV); tính năng yêu cầu | – (1 tiêu chí) | người ở | – (có thể nhiều máy) | – (1 thiết bị) |
| Master | 商品, プラン | Price, Feature | Property | Property (家賃, 敷礼) | Inventory, Price | Model, Price linh kiện |
| Calculation | 初期/月額 | license×user, setup, customize | – (phí môi giới nếu đến bước hợp đồng) | 敷金+礼金+仲介+前家賃 | giá + ship/bảo hành | – (báo giá ở bước sau) |
| Match | – | Feature mapping | ✔ khu vực, ngân sách, 徒歩 | ✔ + điều kiện thú cưng | ✔ spec ↔ mục đích | – |
| Knowledge | giải thích プラン | Base vs Customize | khu vực, vay vốn | điều kiện đăng ký | „Zoom cần spec gì" | triệu chứng → loại lỗi |
| Human-gate | trung tâm 営業支援 xác nhận giá | effort Customize (Dev) | – | 審査 | – | chẩn đoán kỹ thuật |
| Output | 見積依頼書 + 概算見積 | Requirement + GAP + 概算 | Requirement + Matching list | 初期費用概算書 | Báo giá | Phiếu tiếp nhận sửa |

**Kết luận:** cả 6 biểu diễn được bằng 12 khái niệm. Khó nhất: *Match theo ngữ nghĩa* (PC „chạy được Zoom") và *phân loại theo knowledge* (sửa PC, GAP 勤怠) — cần LLM + trích dẫn, không chỉ dữ liệu.

## 2. Các loại rule thực tế

| Loại | Ví dụ | Khai báo bằng dữ liệu? |
|---|---|---|
| Bắt buộc | R006, 顧客名, 営業担当 | ✔ dễ |
| Bắt buộc theo điều kiện | R003: PoE=なし → bắt buộc „phương án cấp nguồn"; thú cưng=có → loại/số con | ✔ (điều kiện so sánh đơn giản) |
| Miền trị / giới hạn | R001 ≤2台/拠点; ngân sách >0 | ✔ |
| Tổng hợp trên nhóm | 導入拠点数 = count(拠点); tổng 台数 | ✔ nếu chỉ count/sum/min/max |
| Tương thích / loại trừ | プラン × số拠点; on-prem × tính năng | ✔ dạng bảng ma trận |
| Công thức giá | R004 theo 拠点, R005 theo 台 khi 設置=必要; 敷金 n tháng | ✔ biểu thức whitelist (qty×price, if) |
| Giá bậc thang / tối thiểu | license theo bậc số user; 仲介手数料 3%+6万 | ◐ cần bảng bậc + hàm min/max |
| Ngày tháng | 見積希望日 ≥ 依頼日; bảo hành còn hạn | ◐ cần lịch ngày làm việc |
| Lọc/khớp master | giá ≤5万, 徒歩≤10分 | ✔ với tiêu chí số; ✘ với tiêu chí ngữ nghĩa |
| Phân loại theo knowledge | triệu chứng → lỗi nguồn/mainboard | ✘ LLM + RAG, người xác nhận |
| Chuẩn hóa / đồng nghĩa | „4,000万", „1LDK", „管理費込み?" | ◐ bảng đồng nghĩa + LLM trích xuất |
| Human-gate | giá thẩm định, effort | ✔ chỉ cần cờ trên field |

## 3. Tình huống biên của hội thoại

| Tình huống | Hành vi mong muốn |
|---|---|
| „Không biết" | Ghi `unknown`, không hỏi lại vòng lặp; nếu bắt buộc → hồ sơ ở lại Draft, đưa vào danh sách „要確認" khi bàn giao |
| Đổi ý | Ghi đè có lịch sử, chạy lại rule + tính lại; nếu đã xác nhận → quay về Draft |
| Mâu thuẫn | „2拠点" nhưng kể 3 nơi; 東京3台 vi phạm R001 → không tự sửa, nêu Rule ID, đưa lựa chọn (giảm台 / tách拠点 / đổi plan) |
| Nhiều yêu cầu một lúc | Một câu nhiều giá trị → điền nhiều trường; hai nghiệp vụ (顔認証 + 勤怠) → tách 2 hồ sơ, hỏi làm cái nào trước |
| Đính kèm file | Danh sách 拠点 Excel, ảnh thiết bị → giá trị `extracted` kèm nguồn (sheet/ô), người dùng xác nhận theo lô |
| Ngoài master | „Cプラン", model PC lạ → master đóng: báo không có + gợi ý gần nhất; master mở: nhận nhưng gắn cờ; không bao giờ tự tạo đơn giá |
| Hỏi ngược („Aプランとは?") | Trả lời từ master/knowledge có trích dẫn, không đổi trạng thái, quay lại câu hỏi đang dở |
| Đơn vị mơ hồ | „予算4000" → xác nhận 万円; ngân sách thuê có gồm 管理費? |
| Ngoài thẩm quyền | „giảm giá 10% nhé", „định giá giúp" → từ chối, ghi vào 特記事項, chuyển người |

## 4. Vòng đời hồ sơ

| Trạng thái | Vào khi | Ra khi |
|---|---|---|
| **Draft** | tạo hồ sơ (router chọn process) | luôn lưu được, kể cả thiếu |
| **Ready** | đủ trường bắt buộc (gồm điều kiện), 0 rule error, mọi giá có nguồn master | sửa bất kỳ → Draft |
| **Confirmed** | người dùng xác nhận bản tóm tắt; gắn hash nội dung | sửa → Draft, hash cũ vô hiệu |
| **Handed-off** | xuất JSON/Excel + gửi người có thẩm quyền | người nhận trả lại → Returned |
| **Returned** | người nhận yêu cầu bổ sung (kèm ghi chú) | sửa → Draft |
| **Closed / Cancelled** | người nhận chấp nhận / người dùng hủy | – |

Warning không chặn Ready nhưng phải hiển thị trong bản xác nhận. Human-gate field để trống không chặn bàn giao (đó là việc của người nhận).

## 5. Tiêu chí nghiệm thu „generic" (đo được)

| AC | Tiêu chí | Đo bằng |
|---|---|---|
| AC1 | Cùng một engine (git hash code không đổi) chạy ≥3 process thuộc 3 mảng (顔認証, 賃貸初期費用, sửa PC) | diff code = 0 |
| AC2 | Thêm process mới (vd PBX/Camera) chỉ bằng file cấu hình trong ≤60 phút | thời gian, không đụng code |
| AC3 | Đổi R001 từ 2→3: ca „東京3台" từ error thành pass | 1 ca kiểm thử |
| AC4 | Thêm field bắt buộc „駐車場有無": agent tự hỏi ở lượt kế, output có cột mới | 1 ca kiểm thử |
| AC5 | Đổi đơn giá master → tổng tính lại đúng 100%; mọi dòng chi phí có ID master | đối chiếu với tính tay |
| AC6 | Cố xác nhận khi thiếu / còn error → bị từ chối 100% | ca thử cố ý |
| AC7 | Không hỏi lại trường đã có giá trị; tối đa 1 câu hỏi chính/lượt | đọc log |
| AC8 | Mọi giá trị trong output có nguồn (chat/file/master) | kiểm JSON |
| AC9 | Output JSON hợp lệ schema; Excel dùng công thức, không số cứng | validator |

## 6. Điểm mơ hồ cần hỏi lại người giao việc

1. PoC chỉ cần 顔認証 đầy đủ + 1 nghiệp vụ khác để chứng minh generic, hay phải demo cả 3 mảng?
2. Người chat là **sales nội bộ** (đề bài 顔認証) hay **khách cuối** (ví dụ BĐS/PC)? Ảnh hưởng giọng văn, quyền xem giá, mức chi tiết.
3. Agent phủ bước nào trong quy trình 8–9 bước — chỉ tiếp nhận/báo giá hay cả theo dõi sau?
4. „Xác nhận" là ai: sales tự xác nhận, hay 営業支援センター duyệt (2 cấp)?
5. Bàn giao qua kênh nào (file, email, hệ thống)? PoC chỉ cần xuất file?
6. Ai viết cấu hình: dev (JSON/YAML), BA qua UI, hay AI sinh từ tài liệu rồi người sửa? Mức tự động mong muốn?
7. Thuế (税抜/税込), làm tròn, quy tắc đánh số 案件番号?
8. Excel phải đúng format mẫu, hay JSON + Excel tối thiểu là đủ?
9. Ngôn ngữ hội thoại: chỉ tiếng Nhật, hay cả tiếng Việt?
10. Rule pháp lý (上限 仲介手数料, 重要事項説明) có trong phạm vi không, hay chỉ rule nội bộ?
11. Master bên ngoài (Property/Inventory) là snapshot hay cần cập nhật theo thời gian thực?
