# D7: tiêu chí chấm OCR bản scan (viết trước khi chạy bộ chưa mở, 2026-11-30)

## Model và cách chạy
- Hai model: HunyuanOCR (cấu hình LocalAI đang dùng) và OvisOCR3 (0.8B, vLLM, prompt `document_markdown` của model card, temperature 0, 16384 token). Không thêm model khác.
- Luồng LocalAI, không sửa code LocalAI: mỗi trang scan là một PDF 1 trang, đưa vào container `localai-embedding`; LocalAI tự chuyển PDF thành ảnh (`ai.vision_toc._render_pdf_pages_to_images`, 200 dpi), gọi OCR từng trang (`ai.utils_HunyanOCR.ocr_with_hunyanOCR_vllm`), giữ bước thử lại và làm sạch chữ của LocalAI. Ovis được đặt vào đúng chỗ gọi HunyuanOCR (`out/localai_hy/in_container.py`, `HY_SWAP=ovis`). Kết quả chấm là `final.txt`, chữ LocalAI giữ lại cho trang.
- Mỗi model chạy 1 lần trên cùng một danh sách trang (`bench/d7_holdout_pages.txt`): chọn chỉ theo tên file và số trang, trước khi xem bất kỳ đầu ra nào; đủ 5 file nhóm C (hoá đơn, báo giá, đơn đặt hàng, nơi phép kiểm tính tiền áp dụng), 2–3 file mỗi nhóm A, B, D (có một file tiếng Anh ở A và ở D), tối đa 3 trang đầu mỗi file: 26 trang. Lần chạy toàn bộ 96 trang bị dừng sau vài phút theo yêu cầu người dùng, trước khi có đầu ra nào. Code chấm và script luồng LocalAI là bản commit 2badea3; danh sách trang thêm sau commit đó.

## Bộ đo
- Bộ chính: `data/holdout_excel/scan/` (20 file, 96 trang, đo 26 trang, do agent khác tạo, chưa mở; mở cho D7 theo quyết định của người dùng 2026-11-30). Đáp án ở `data/_answer_key/excel_holdout/`, chỉ agent chấm được đọc.
- Bộ dùng để viết bộ chấm: 45 trang scan giả lập của `data/excel_fake/pdf` (`out/d7/picks.json`), số chỉ để tham khảo.
- Trang của file có sheet rộng hơn khổ giấy bị bỏ khỏi bảng số chính, như D6 (một dòng Excel bị in sang nhiều trang nên đáp án không gán được ô cho đúng trang; `bench.eval_d6_tools.cut_by_columns`). Số trang bị bỏ được ghi ra.

## Đáp án dùng để chấm
Mỗi trang: danh sách ô in ra trên trang đó, mỗi ô có `text` (chữ như in), `n` (NFKC, bỏ khoảng trắng), `type` (text / number / …), `table_id` (bảng chứa ô, hoặc không), `pages`. Agent chấm chuyển đáp án của bộ chưa mở về dạng này mà không đổi chỉ số; nếu đáp án thiếu trường nào thì ghi rõ chỉ số nào không chấm được.

## Chỉ số (`bench/eval_d7_ocr.py`, `bench/analyze_d7_ocr.py`)
1. Chữ: ô chữ có trong `final.txt` (NFKC, bỏ khoảng trắng).
2. Số: ô số từ 3 chữ số, đúng nguyên chuỗi và đứng riêng.
3. Bảng: bảng markdown và HTML trong `final.txt`; ô bảng khớp, tách, gộp, hàng, cột theo tiêu chí D6.
4. Lỗi ký tự, trên ô không đọc đúng:
   - số: định dạng (cùng chữ số, khác dấu phân cách hoặc ký hiệu), nhầm chữ số (cùng độ dài, khác 1–2 chữ số, giữ cặp nhầm), thiếu / thừa một chữ số, không đọc ra;
   - chữ (từ 4 ký tự mới xét nhầm): chữ Trung giản thể (ký tự đọc ra không có trong Shift_JIS-2004), nhầm chữ Hán, nhầm ký tự khác, đọc một phần, không đọc ra.
5. Lỗi cấu trúc bảng: ô bảng khớp, gộp, tách, số bảng HTML, số thẻ `<img>`.
6. Phép kiểm (`ingest/page_checks.check_table`: số lượng × đơn giá = thành tiền, cộng dòng = dòng tổng) trên mọi bảng của `final.txt`:
   - dòng có số đọc sai: dòng có ô số mà giá trị không phải số nào in trên trang;
   - bắt được: dòng đó trượt phép nhân, hoặc bảng của nó có dòng tổng không khớp;
   - báo nhầm: phép nhân trượt ở dòng không có số sai, dòng tổng không khớp ở bảng không có số sai;
   - số 1–2 chữ số thường in ở nhiều chỗ trên trang nên số sai loại này có thể không thấy: số dòng sai là mức tối thiểu.
7. Thời gian mỗi trang, số trang bị cắt (lần gọi model dừng vì hết token).

Không đổi chỉ số, ngưỡng hay cách chuẩn hoá sau khi chạy bộ chưa mở.

## Sửa bộ chấm khi viết trên bộ dev
1. Chữ ngắn (2–3 ký tự) từng được so với mọi đoạn cùng độ dài của trang nên khớp nhầm vào chỗ khác (`目視` với `|視`): nay chỉ xét nhầm ký tự với chữ từ 4 ký tự, mọi ký tự khác nhau phải là chữ ở cả hai bên.
2. Trang của file sheet rộng từng được chấm (33 số "không đọc ra" ở một trang 300 cột, cả hai model như nhau, do đáp án gán ô sang trang khác): nay bỏ, như D6.
