# Báo cáo ngắn: AI đọc file Excel báo giá

## 1. Bài toán
- Sales đưa file Excel báo giá, hỏi bằng tiếng Nhật (ví dụ "giá vốn bao nhiêu?"). AI phải trả đúng số và chỉ ra ô nguồn.
- **Khó:** file là biểu mẫu trình bày cho khách, không phải bảng gọn.
  - 233–429 vùng ô gộp mỗi file
  - giá vốn nằm sát cột giá bán (ngoài vùng in)
  - tên công ty nằm trong text box (hình vẽ)
  - ngày lưu dạng số (45881 = 12/08/2025)
- **Dữ liệu thử:** 9 file báo giá thật, 90 câu hỏi. Câu hỏi do AI độc lập viết, chấm mù.

## 2. LocalAI (hệ thống hiện tại): không dùng được
- **Cơ chế:** mỗi file Excel thành 1 bảng trong PostgreSQL (dòng đầu là tên cột). AI viết code pandas (PandasAI) để tính trên bảng. OpenSearch gợi ý giá trị có thật trong dữ liệu.
- **Vấn đề:** code upload **từ chối file có ô gộp**, nên cả 9 file bị chặn ngay. → Ảnh `7_localai.png`
- **Nên học:** gợi ý giá trị có thật, tự chạy lại khi kết quả rỗng.

## 3. Cách 1: AI đọc cả file
- **Công nghệ:** SpreadsheetLLM (Microsoft).
- **Cơ chế:** chuyển sheet thành văn bản, mỗi ô ghi `địa chỉ, giá trị` (ví dụ `N27, 5980`), rồi đưa cả sheet cho AI đọc.
- **Đã thử thêm:**
  - nén sheet;
  - khoanh vùng trước rồi đọc (Chain of Spreadsheet);
  - cho AI tự gọi hàm tra cứu (agent).

  Cả ba đều **kém hơn** đọc cả file, vì file nhỏ, không cần nén hay chia nhỏ.
- **Kết quả: 84/90 (93%)**, tốt nhất.
- **Lỗi còn lại:** lấy nhầm cột giá vốn bên cạnh; không thấy tên công ty trong text box. → Ảnh `3_loi_cach1.png`

## 4. Cách 2: code bóc dữ liệu vào database, AI tra bằng SQL
- **Cơ chế:**
  1. Code đọc công thức để biết cấu trúc: `=SUM(...)` là nhóm dòng và tổng của nhóm; `=đơn giá × số lượng` là thành tiền.
  2. AI gắn nhãn: giá bán hay giá vốn, phí tháng hay phí ban đầu.
  3. Lưu vào database SQLite.
  4. Khi hỏi, AI viết câu lệnh SQL để lấy số.
- **Kết quả: 74/90 (82%)** khi có nhãn, 47/90 khi không có nhãn.
- **Vì sao kém hơn:** AI chỉ thấy từng mảnh kết quả, nên hay chọn nhầm. Có câu database trả đúng 455 nghìn mà AI vẫn chọn 223 nghìn. → Ảnh `5_truy_van_sql.png`
- **Điểm hay:** code tự kiểm phép tính và **tìm ra 2 lỗi thật** trong file (ví dụ ghi 168 nghìn, trong khi 120 × 1.500 = 180 nghìn). → Ảnh `6_kiem_so.png`

## 5. Kết quả

| Cách | Đúng |
|---|---|
| LocalAI | Không chạy được |
| **Cách 1: AI đọc cả file** | **93%** |
| Cách 2: database + SQL | 82% |

→ Ảnh `1_tong_hop.png`

## 6. Bài học
- Câu hỏi tự viết cho 87/90, câu hỏi do người khác viết chỉ còn 17/30. **Phải đo bằng câu hỏi độc lập.**
- Sửa code theo đúng lỗi của bộ câu hỏi thì đạt 90/90, nhưng chạy sang file loại khác (bảng giá, tồn kho) thì sai. **Code viết riêng cho một mẫu file thì không dùng chung được.**

## 7. Đề xuất
**Dùng Cách 1 làm lõi, thêm code để:**
1. đọc đủ file: text box, công thức, đánh dấu cột không in (giá vốn);
2. đổi ngày bằng code, không để AI tự đổi;
3. kiểm lại câu trả lời của AI với ô nguồn, lệch thì cảnh báo;
4. tự kiểm phép tính trong file để báo lỗi.

Code đã viết xong, **chưa đo**.

## 8. Cần hỗ trợ
- File báo giá thật của **công ty khác**
- File của **các phòng ban khác**
- **Câu hỏi thật** của sales

→ Có các dữ liệu này mới xác nhận được cách làm dùng chung được.

---
**Model:** Gemma 4 26B (Google), chạy bằng vLLM trên GPU thuê (Vast.ai). Mọi số đo trên file của 1 công ty, chạy 1 lượt.
