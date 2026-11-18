# Script trình bày: AI Agent đọc file Excel báo giá

Thời lượng khoảng 12–15 phút. Phần [ngoặc vuông] là chỉ dẫn (mở ảnh nào), không đọc ra.

---

## 1. Mở đầu (1 phút)

Hôm nay em báo cáo phần xử lý file Excel báo giá cho AI Agent.

Bài toán là: sales tải file báo giá lên và hỏi bằng tiếng Nhật, ví dụ "ai phụ trách báo giá này", "phí ban đầu gồm thuế bao nhiêu", "giá vốn bao nhiêu". Agent phải trả lời đúng con số, và chỉ ra con số đó lấy ở ô nào trong file.

Em làm 2 việc:
- đánh giá xem LocalAI hiện tại xử lý được file báo giá không;
- thử các cách làm mới và so sánh chúng trên cùng một bộ câu hỏi.

Lưu ý trước về số liệu: tất cả đo trên 9 file báo giá của một công ty, mỗi cách chạy 1 lượt. Số liệu dùng để so sánh các cách với nhau, chưa phải con số cuối cùng cho production.

---

## 2. Vì sao file báo giá khó (1,5 phút)

File báo giá không phải bảng dữ liệu, mà là biểu mẫu trình bày cho khách. Em đo được mấy đặc điểm sau:

- **Ô gộp:** mỗi file có từ 233 đến 429 vùng ô gộp.
- **Bố cục:** có 2 mẫu, và mỗi báo giá có 2 khối tiền là phí hàng tháng và phí ban đầu. Mỗi khối có tiểu kế, thuế, tổng gồm thuế riêng.
- **Giá vốn và lãi:** nằm ngoài vùng in, ngay sát cột giá bán. In ra thì khách không thấy, nhưng trong file thì nằm cạnh nhau.
- **Tên công ty phát hành:** nằm trong text box, tức là hình vẽ chứ không phải ô dữ liệu. Thư viện đọc Excel thông thường như openpyxl hay pandas không đọc được phần này.
- **Công thức nhiều tầng:** từ dòng hàng ra tổng nhóm, ra tổng khối, rồi nhân 1.1 ra tổng gồm thuế.
- **Ngày lưu dạng số:** ví dụ 45881 nghĩa là 12/08/2025. Đổi sai rất dễ lệch đi 1 ngày.

---

## 3. Cách đánh giá (1 phút)

Để kết quả khách quan, em làm như sau:

- **Bộ 90 câu hỏi,** mỗi file 10 câu, gồm thông tin chung, tiền, từng mặt hàng, và giá vốn / lãi. Câu hỏi và đáp án do một agent AI riêng viết. Agent này đọc file nhưng không biết hệ thống của mình làm thế nào.
- **Cùng điều kiện:** cả 3 cách đều dùng chung model Gemma 4 26B, chạy trên vLLM, GPU thuê trên Vast.ai.
- **Chấm mù:** 270 câu trả lời được trộn lẫn và gán mã ngẫu nhiên. Một agent khác chấm mà không biết câu nào thuộc cách nào.

Em làm kỹ phần này vì đã có bài học: lúc đầu em tự viết câu hỏi thì được 87/90, nhưng đổi sang câu hỏi do agent khác viết thì chỉ còn 17/30.

---

## 4. LocalAI (1,5 phút)

[Mở ảnh `7_localai.png`]

Kiến trúc của LocalAI: file upload qua dispatcher viết bằng FastAPI, nạp vào PostgreSQL, mỗi file thành một bảng, dòng đầu là tên cột. Khi hỏi, PandasAI cho LLM sinh code pandas rồi server chạy code đó. Có thêm OpenSearch để gợi ý giá trị có thật trong bảng, và tự chạy lại khi kết quả rỗng.

Với bảng phẳng như danh sách khách hàng hay bảng giá thì cách này ổn. Nhưng với báo giá, file bị chặn ngay từ bước upload. Đây là đoạn code kiểm tra: file phải đúng 1 sheet và không được có ô gộp. Trong khi file báo giá nào cũng có hơn 200 vùng ô gộp, nên cả 9 file đều bị từ chối.

Kể cả nếu bỏ qua bước kiểm tra này thì vẫn còn các vấn đề khác:
- ngày dạng số không được đổi;
- số có ký hiệu yên hoặc dấu phẩy bị thành NULL;
- chữ bị chuyển sang chữ thường;
- không phân biệt dòng hàng với dòng tổng, nên cộng trùng.

Điểm nên học từ LocalAI là gợi ý giá trị có thật trong dữ liệu, và cơ chế tự chạy lại khi kết quả rỗng.

---

## 5. Phương pháp 1: LLM đọc trực tiếp sheet (2,5 phút)

Ý tưởng lấy từ SpreadsheetLLM của Microsoft: chuyển sheet thành văn bản, mỗi ô ghi kèm địa chỉ, ví dụ "N27 là 5980", rồi đưa cả sheet cho LLM đọc.

Em đã thử các biến thể của nó với gpt-oss-20b:
- **Nén sheet** theo SheetCompressor: điểm còn thấp hơn, vì con số bị tách khỏi tên của nó. File chỉ vài trăm ô nên không cần nén.
- **Chain of Spreadsheet** (tìm vùng trước, đọc sau): khoanh vùng quá hẹp, bỏ sót cột giá vốn.
- **Agent có công cụ** (tự gọi hàm đọc vùng, tìm kiếm, lần theo công thức, tính toán): model gọi hàm sai cú pháp.
- **Cách tốt nhất:** đọc cả sheet, mỗi câu hỏi một lần gọi.

Chuyển sang Gemma 4 26B, cách này đạt **84/90, tức 93%**.

[Mở ảnh `3_loi_cach1.png`]

Đây là 6 câu sai:
- 2 câu lấy nhầm số ở cột giá vốn ngay bên cạnh. Ví dụ hỏi tiền thi công, đáp án 116 nghìn, model trả 33 nghìn, là giá vốn thi công.
- 1 câu không thấy tên công ty, vì tên nằm trong text box.
- Còn lại: 1 câu không tự tính tỷ lệ lãi, 1 câu lẫn tên phòng ban bên bán vào tên khách, 1 câu không trả lời.

Tức là model đọc hiểu tốt. Lỗi chủ yếu do đầu vào thiếu thông tin: cách mã hoá này không có text box, không có công thức, và không cho biết ô nào nằm ngoài vùng in.

---

## 6. Phương pháp 2: Parse → gán nhãn → database → SQL (3 phút)

Ý tưởng là dùng code để hiểu cấu trúc, LLM chỉ lo phần ý nghĩa, rồi lưu vào database để truy vấn. Cách này giống hướng của LocalAI, nhưng phần đọc file làm riêng cho biểu mẫu.

Có 4 bước:
1. **Code phân tích công thức.** Ví dụ `=SUM(T27:W32)` cho biết đó là một nhóm dòng hàng và ô tổng của nhóm. `=N27*R27` cho biết thành tiền bằng đơn giá nhân số lượng. Với file không có công thức thì code suy ra bằng phép tính. Kèm theo là phép kiểm: tích phải bằng thành tiền, cộng các dòng phải bằng tiểu kế. Sai thì gắn cờ, không tự sửa.
2. **LLM gán nhãn,** chạy 3 lượt rồi lấy đa số: phần nào là giá bán hay giá vốn, phí tháng hay phí ban đầu, các trường đầu báo giá. Sau đó code kiểm lại nhãn.
3. **Lưu SQLite,** 6 bảng, mỗi con số nhớ ô gốc.
4. **Khi hỏi,** LLM viết SQL, tối đa 3 truy vấn, chỉ đọc, rồi trả lời.

Kết quả:
- Không gán nhãn: **47/90**. 35 câu LLM không tìm ra số.
- Có gán nhãn: **74/90, tức 82%**, thấp hơn đọc trực tiếp.

[Mở ảnh `5_truy_van_sql.png`]

Đây là ví dụ rõ nhất. Hỏi phí ban đầu chưa thuế, đáp án 455 nghìn. Truy vấn của LLM **đã trả về đúng con số 455 nghìn**, nhưng LLM lại chọn 223 nghìn, tức là chỉ một phần. Khi phải ghép từng mảnh dữ liệu qua truy vấn, LLM dễ chọn nhầm. Ngoài ra còn các lỗi: nhãn giá vốn / giá bán sai thì trả lời sai theo, và đổi ngày lệch 1 ngày.

[Mở ảnh `6_kiem_so.png`]

Tuy vậy, phần code kiểm phép tính có giá trị riêng. Nó phát hiện **2 lỗi có thật trong file** báo giá của công ty khác:
- một dòng ghi 168 nghìn, trong khi 120 nhân 1.500 là 180 nghìn;
- một tổng ghi 2,7 triệu, trong khi cộng các dòng ra 2,75 triệu.

Đây là việc mà LLM đọc trực tiếp không làm được.

---

## 7. Bài học về overfit (1 phút)

Em muốn nói thẳng một điểm. Sau khi xem các lỗi trên, em thử sửa code theo đúng các lỗi đó và đạt 90/90. Nhưng em không dùng con số này làm kết luận, vì nó được sửa theo chính bộ câu đang đo.

Em cho một agent khác review độc lập, chạy code đó trên 29 file của các công ty khác như bảng giá, tồn kho. Kết quả là code hiểu sai nhiều chỗ, ví dụ gán giá của sản phẩm này cho sản phẩm khác.

Bài học: logic viết riêng theo mẫu báo giá thì không dùng chung được. Điểm cao trên bộ câu đã dùng để sửa code không có nghĩa là làm tốt với file mới.

---

## 8. Kết luận và đề xuất (2 phút)

[Mở ảnh `1_tong_hop.png`]

Tổng kết trên cùng 90 câu:

| Cách | Kết quả |
|---|---|
| LocalAI | Không chạy được |
| Đọc trực tiếp sheet | **93%** |
| SQL có nhãn | 82% |
| SQL không nhãn | 52% |

Đề xuất của em là lấy cách đọc trực tiếp làm lõi, và dùng code bổ sung đúng phần nó còn thiếu:
1. **Đọc đầy đủ file:** mọi sheet, công thức, text box, vùng in, ô ẩn. Công thức chưa có kết quả thì code tự tính bằng Decimal.
2. **Phép kiểm chung để gắn cờ:** ô ẩn, gạch ngang, công thức bất thường.
3. **Chuyển thành văn bản** theo cách của SpreadsheetLLM, nhưng ghi thêm công thức và đánh dấu ô không in, để model phân biệt được giá vốn với giá bán.
4. **Một lần gọi LLM,** trả JSON theo schema bắt buộc.
5. **Code đối chiếu câu trả lời với ô nguồn.** Lệch thì cảnh báo. Ngày lưu dạng số do code đổi, không để LLM tự đổi.

Như vậy hệ thống không chỉ là chatbot: dữ liệu được đọc đầy đủ, mỗi con số có nguồn, và code kiểm lại. Cách này cũng không có logic riêng cho mẫu báo giá nào.

Code phần này đã viết xong và qua kiểm thử không cần LLM, nhưng **chưa chạy đo với LLM**. SQL vẫn cần cho bảng lớn và câu hỏi trên nhiều file. Phần đó làm sau.

---

## 9. Rủi ro và bước tiếp theo (1 phút)

Rủi ro:
- mới có báo giá thật của 1 công ty;
- câu hỏi do AI viết, chưa phải câu sales hỏi thật;
- chưa thử bảng giá, danh sách, quy định, và câu hỏi trên nhiều file.

Bước tiếp theo:
1. **Em cần thêm dữ liệu thật:** báo giá của công ty khác, file của các phòng ban, và câu hỏi thật của sales. Đây là phần em cần anh/chị hỗ trợ.
2. Đo phương án đề xuất trên bộ 90 câu và bộ 30 câu đã chuẩn bị cho 23 file của 5 công ty.
3. Khoá code và đo một lần trên dữ liệu chưa từng mở.

Em xin hết.

---

## Câu hỏi PM có thể hỏi

**Sao không dùng luôn LocalAI rồi sửa thêm?**
> Vướng ngay từ bước upload và cách nạp dữ liệu: 1 file = 1 bảng, dòng đầu là tên cột. Biểu mẫu không có dạng đó. Muốn dùng thì phải làm lại phần đọc file, không chỉ sửa prompt.

**Đọc trực tiếp thì khác gì chatbot?**
> Phần đọc file do code làm, đầy đủ, lần nào chạy cũng ra cùng kết quả. Câu trả lời phải kèm ô nguồn, và code kiểm lại: lệch thì cảnh báo. Code cũng tự kiểm phép tính trong file và đã bắt được lỗi thật.

**93% có đủ dùng chưa?**
> Đây là số trên file của 1 công ty, chạy 1 lượt. Phải đo thêm trên file mới thì mới biết con số thật. Trong 6 câu sai, phần lớn đã có hướng sửa bằng code (text box, giá vốn, đổi ngày).

**File lớn thì sao?**
> File báo giá hiện tại tối đa khoảng 23 nghìn ký tự, vừa với context của model. File lớn hơn sẽ cần truy vấn và lọc trước. Phần này chưa làm.

**Sao không dùng SQL nữa?**
> Đo thực tế thì SQL kém hơn trên biểu mẫu: 82% so với 93%. Có câu database trả đúng số mà LLM vẫn chọn nhầm. SQL sẽ dùng cho bảng lớn và câu hỏi trên nhiều file.

**Dùng model gì, chạy ở đâu?**
> Gemma 4 26B, kiến trúc MoE, khoảng 4B tham số hoạt động mỗi token, bản FP8. Chạy trên vLLM với GPU RTX PRO 5000 48 GB thuê trên Vast.ai. Model nhỏ gpt-oss-20b kém hơn rõ.

**Số liệu có tin được không?**
> Câu hỏi và đáp án do agent riêng viết, chấm mù, câu trả lời trộn lẫn. Nhưng vẫn là số dev: 1 công ty, 1 lượt chạy. Em đã ghi rõ giới hạn này trong báo cáo.
