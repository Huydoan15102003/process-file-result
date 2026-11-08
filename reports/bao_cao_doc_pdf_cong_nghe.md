# Báo cáo đọc PDF: công nghệ đã thử nghiệm

Ngày: 2026-11-08. Bản chia sẻ trên Claude: https://claude.ai/artifact/8N4qpKKJ5d78bgzSqqf9Z1 (file này là bản lưu trữ cùng nội dung).

## Tóm tắt

Đã thử 10 công nghệ đọc PDF thuộc 3 nhóm. Lựa chọn hiện tại: **Camelot + pdfplumber** cho trang có lớp chữ (không cần GPU) và **MinerU** cho trang scan (khoảng 3,2 GB GPU). Tổng cộng nằm trong giới hạn 10–12 GB mà PM đặt ra.

- **Bài toán:** đọc đúng số và cấu trúc bảng trong PDF báo giá của công ty, kể cả công ty và ngành chưa từng thấy, rồi đưa cho các bước sau xử lý.
- **Ràng buộc:** một model hoặc một giải pháp tối đa 10–12 GB GPU. Các VLM lớn (Qwen 27B, Gemma 31B) đọc tốt nhất nhưng cần 17–28 GB, nên chỉ dùng làm mốc so sánh.
- **3 nhóm đã thử:** (A) đọc lớp chữ có sẵn trong PDF, (B) OCR và phân tích tài liệu bằng model nhỏ, (C) VLM lớn làm mốc.
- **Phần này chỉ giới thiệu công nghệ.** Số đo chi tiết và kết luận cuối nằm ở phần Kết quả (viết sau). Mọi số trong báo cáo đo trên bộ file đã soi (số dev).

## Tiêu chí chọn công nghệ để thử

Một công nghệ được đưa vào thử khi đáp ứng 5 tiêu chí dưới đây, hoặc khi cần nó làm mốc so sánh.

| Tiêu chí | Yêu cầu | Vì sao |
| --- | --- | --- |
| GPU | Tối đa 10–12 GB cho cả giải pháp | Giới hạn do PM đặt; máy dùng chung với các dịch vụ khác |
| License | Dùng thương mại được; không GPL, AGPL, NC; không dùng thư viện PyMuPDF | Quy định của dự án; dùng nội bộ trong công ty vẫn tính là thương mại |
| Chạy tại chỗ | Chạy trên máy công ty, không gửi file ra ngoài | Báo giá là dữ liệu khách hàng |
| Tiếng Nhật | Đọc được chữ Hán, kana, số và ký hiệu tiền tệ của Nhật | Tài liệu chủ yếu bằng tiếng Nhật |
| Cấu trúc | Ra được bảng (hàng, cột, ô gộp) và khối, không chỉ chữ phẳng | Cái khó là tách đúng các khối giá, không phải đọc chữ |

Trước khi chọn công cụ, hệ thống xem từng trang có lớp chữ (chữ có sẵn trong PDF) hay là ảnh scan. Vì vậy công nghệ được chia thành nhóm đọc lớp chữ và nhóm đọc ảnh.

## Bảng tóm tắt

Hai công nghệ đang dùng, tám công nghệ đã loại hoặc chỉ làm mốc. GPU và tốc độ đo trên máy công ty (RTX 5060 Ti / 4060 Ti 16 GB); riêng Qwen và Gemma chạy trên máy thuê.

| Công nghệ | Nhóm | Xuất xứ | License | GPU đo được | Tốc độ | Trạng thái |
| --- | --- | --- | --- | --- | --- | --- |
| Camelot | A. Lớp chữ | Cộng đồng mã nguồn mở (camelot-dev) | MIT | 0 | khoảng 1 giây/file | **Đang dùng** (trang có lớp chữ) |
| pdfplumber | A. Lớp chữ | Cộng đồng mã nguồn mở (Jeremy Singer-Vine) | MIT | 0 | dưới 1 giây/file | **Đang dùng** (chữ ngoài bảng); loại phần dựng bảng |
| Docling | A. Lớp chữ | IBM Research | MIT | có dùng | khoảng 1,7 giây/file | Loại |
| MinerU | B. OCR model nhỏ | OpenDataLab, Shanghai AI Lab (Trung Quốc) | Apache 2.0 + điều khoản riêng | 3,2 GB | khoảng 3–6 giây/trang | **Đang dùng** (trang scan) |
| PaddleOCR-VL 1.6 | B. OCR model nhỏ | Baidu (Trung Quốc) | Apache 2.0 | 12,7 GB | khoảng 11 giây/trang | Loại: vượt GPU |
| PP-StructureV3 | B. OCR model nhỏ | Baidu (Trung Quốc) | Apache 2.0 | 6,8 GB | khoảng 1,5 giây/trang | Loại |
| YomiToku | B. OCR model nhỏ | MLism (Nhật) | CC BY-NC-SA 4.0 | 2,6 GB | khoảng 0,7 giây/trang | Loại: license |
| HunyuanOCR | B. OCR model nhỏ | Tencent (Trung Quốc) | License riêng của Tencent | 6,8 GB | khoảng 14 giây/trang | Loại |
| Qwen3.6 / 3.8 27B | C. VLM lớn | Alibaba (Trung Quốc) | Apache 2.0 | khoảng 28 GB | vài phút/trang | Mốc so sánh |
| Gemma 4 31B | C. VLM lớn | Google | Apache 2.0 | khoảng 17 GB | vài phút/trang | Mốc so sánh |

## Nhóm A: đọc lớp chữ có sẵn trong PDF

PDF xuất từ Excel, Word hay phần mềm đã chứa sẵn từng ký tự kèm vị trí (lớp chữ). Nhóm này lấy thẳng lớp chữ đó, nên số chính xác tuyệt đối, không cần GPU. Điểm chung: không đọc được file scan, và không thấy nội dung vẽ bằng hình (ô tích, con dấu).

### Camelot

Thư viện chuyên tìm và dựng bảng từ lớp chữ PDF. **Đang dùng** cho trang có lớp chữ.

| Mục | Nội dung |
| --- | --- |
| Khái niệm | Dựng lưới ô của bảng theo 2 cách: theo đường kẻ (lattice) hoặc theo khoảng trắng giữa các cột (network/stream); chế độ auto tự chọn cho từng trang |
| Xuất xứ | Dự án mã nguồn mở [camelot-dev/camelot](https://github.com/camelot-dev/camelot) |
| Dùng để làm gì | Lấy bảng (hàng, cột, ô) từ PDF có lớp chữ |
| Cấu hình đã chạy | Camelot 2.0.0, chế độ auto; chuyển trang thành ảnh bằng pdfium; không cài phần Ghostscript (AGPL); chữ ngoài bảng lấy từ pdfplumber |
| License | MIT, dùng thương mại được |
| Tài nguyên | Không cần GPU; khoảng 1 giây/file; chạy lại ra kết quả y hệt |
| Review | Tự công bố trên ICDAR-2013: TEDS khoảng 0,78 (lattice). Đo độc lập ([arXiv 2511.16134](https://arxiv.org/abs/2511.16134)): F1-TEDS 0,68 trên báo cáo có kẻ bảng |
| Điểm mạnh | Giữ dòng bảng tốt nhất trong các công nghệ đã thử, kể cả so với VLM 27B; tách đúng các khối phí tháng / phí ban đầu thành bảng riêng; có toạ độ từng ô |
| Điểm yếu | Gộp dòng khi bảng chỉ kẻ đường dọc, còn các dòng phân cách bằng màu nền; có lúc gộp hai bảng đặt cạnh nhau, hoặc gộp dòng dữ liệu với dòng tổng; không ghép được nhãn với giá trị trong biểu mẫu |
| Vì sao thử | Benchmark độc lập xếp Camelot cao hơn pdfplumber trên bảng có kẻ; license MIT; không phụ thuộc PyMuPDF |

### pdfplumber

Thư viện đọc lớp chữ PDF kèm toạ độ từng ký tự, đường kẻ và ô màu. **Đang dùng** để đọc chữ ngoài bảng; phần dựng bảng của nó đã bị thay bằng Camelot.

| Mục | Nội dung |
| --- | --- |
| Khái niệm | Đọc từng ký tự, đường kẻ, hình chữ nhật trong PDF; tìm bảng theo đường kẻ |
| Xuất xứ | Dự án mã nguồn mở [jsvine/pdfplumber](https://github.com/jsvine/pdfplumber), xây trên pdfminer.six |
| Dùng để làm gì | Lấy chữ theo dòng, vị trí từng chữ; kiểm lớp chữ có hỏng không (ký tự không đổi được ra chữ, hình phủ trang) |
| Cấu hình đã chạy | pdfplumber 0.11.10, trong bộ đọc cũ của dự án (`ingest/pdf_reader.py`) |
| License | MIT |
| Tài nguyên | Không cần GPU; dưới 1 giây/file; kết quả lặp lại y hệt |
| Review | Đo độc lập ([arXiv 2511.16134](https://arxiv.org/abs/2511.16134)): F1-TEDS 0,54 trên báo cáo có kẻ bảng, 0,12 trên bài báo khoa học |
| Điểm mạnh | Nhanh, ổn định, chi tiết đến từng ký tự và màu nền; là nền để kiểm lớp chữ |
| Điểm yếu | Với PDF xuất từ Excel, thường coi cả sheet là một bảng lớn; mất ô ở bảng tô màu; không tìm được bảng không kẻ |
| Vì sao thử | Là bộ đọc sẵn có của dự án, dùng làm mốc cho nhóm lớp chữ |

### Docling

Bộ công cụ chuyển tài liệu thành dữ liệu có cấu trúc, dùng model AI để nhận bố cục và dựng bảng. **Đã loại.**

| Mục | Nội dung |
| --- | --- |
| Khái niệm | Model nhận bố cục trang (tiêu đề, đoạn, bảng, hình) cộng model TableFormer dựng ô bảng, chạy trên lớp chữ |
| Xuất xứ | IBM Research phát triển, nay là dự án [docling-project](https://github.com/docling-project/docling) |
| Dùng để làm gì | Chuyển PDF thành Markdown/JSON có bảng, dùng nhiều trong hệ thống RAG |
| Cấu hình đã chạy | Docling 2.148, tắt OCR (chỉ đọc lớp chữ), bật dựng bảng |
| License | Code MIT; trọng số model Apache 2.0 / CDLA-Permissive |
| Tài nguyên | Có dùng GPU (ít); khoảng 1,7 giây/file |
| Review | Đo độc lập ([arXiv 2511.16134](https://arxiv.org/abs/2511.16134)): cao nhất, F1-TEDS 0,79–0,90 trên 3/4 bộ. Có lỗi đang mở với tiếng Nhật: dựng sai bảng hoá đơn ([#2338](https://github.com/docling-project/docling/issues/2338)), lệch ô khi lớp chữ CJK không chuẩn ([#4083](https://github.com/docling-project/docling/issues/4083)) |
| Điểm mạnh | Benchmark độc lập tốt nhất với bảng không kẻ; ra cấu trúc đầy đủ (tiêu đề, đoạn, bảng) |
| Điểm yếu | Trên báo giá tiếng Nhật của mình tách nhóm tổng kém; coi biểu mẫu là hình rồi bỏ qua nội dung; nặng và chậm hơn Camelot |
| Vì sao thử | Benchmark độc lập tốt nhất cho bảng không kẻ; license thoáng; không dùng PyMuPDF |

## Nhóm B: OCR và phân tích tài liệu bằng model nhỏ

Nhóm này đọc ảnh trang nên dùng được cho file scan, FAX, ảnh chụp. Tất cả đều nhỏ (dưới 2B tham số cho phần model chính), nên có khả năng vừa giới hạn GPU. Cái giá phải trả: có thể đọc sai chữ hoặc số, và không hiểu nghĩa như VLM lớn.

### MinerU

Bộ công cụ chuyển tài liệu thành Markdown/JSON, ghép nhiều model nhỏ với một VLM 1.2B. **Đang dùng** cho trang scan.

| Mục | Nội dung |
| --- | --- |
| Khái niệm | Mức standard: model nhận bố cục, đọc chữ (PP-OCRv6), dựng bảng, cộng VLM MinerU2.5-Pro 1.2B đọc từng vùng |
| Xuất xứ | OpenDataLab, Shanghai AI Laboratory ([opendatalab/MinerU](https://github.com/opendatalab/MinerU)) |
| Dùng để làm gì | Chuyển PDF, ảnh thành văn bản có cấu trúc (đoạn, bảng HTML, công thức), có toạ độ từng khối |
| Cấu hình đã chạy | MinerU 4.1.7 (ngày 04/11/2026), mức standard, chế độ chỉ đọc ảnh; VLM chạy bằng llama.cpp; tắt telemetry, không dùng dịch vụ parse từ xa |
| License | Apache 2.0 cộng điều khoản riêng: phải mua license khi trên 100 triệu người dùng/tháng hoặc doanh thu trên 20 triệu USD/tháng; phải ghi rõ có dùng MinerU nếu cung cấp dịch vụ online cho bên thứ ba. Công ty dùng nội bộ thì không vướng. Code từng là AGPL đến bản 3.1 (04/2026) |
| Tài nguyên | 3,2 GB GPU; khoảng 3–6 giây/trang (mỗi lần gọi mất thêm khoảng 10 giây nạp model) |
| Review | [Card model](https://huggingface.co/opendatalab/MinerU2.5-Pro-2605-1.2B): OmniDocBench v1.6 TEDS 93,4, chỉ sau PaddleOCR-VL 1.6 (94,8). OmniDocBench do chính nhóm MinerU duy trì. Chưa có benchmark tiếng Nhật công bố |
| Điểm mạnh | Ngang PaddleOCR-VL về cấu trúc nhưng chỉ tốn khoảng 1/4 GPU; đọc chữ Hán gần như không sai; đọc được ô tích |
| Điểm yếu | Có lúc mất dấu trừ của dòng giảm giá; chỉ có toạ độ cả bảng, không có toạ độ từng ô; chưa ghép được nhãn với giá trị trong biểu mẫu |
| Vì sao thử | Benchmark chung gần top; license vừa đổi sang cho phép dùng thương mại; VLM nhỏ vừa GPU |
| Cần làm trước khi dùng thật | Bản VLM dạng GGUF đang dùng nằm ở repo của bên thứ ba, không ghi license; phải chuyển sang trọng số chính thức (Apache) chạy qua vLLM. Tránh bản cũ MinerU2.5-2509 (AGPL) |

### PaddleOCR-VL 1.6

Model đọc tài liệu 0.9B của Baidu, đứng đầu nhiều benchmark tài liệu. **Đã loại** vì vượt giới hạn GPU khi chạy theo cách mặc định.

| Mục | Nội dung |
| --- | --- |
| Khái niệm | Model nhận bố cục (PP-DocLayoutV3) cắt trang thành vùng, rồi VLM 0.9B (bộ mã hoá ảnh NaViT + ERNIE-4.5-0.3B) đọc từng vùng |
| Xuất xứ | Baidu, họ PaddleOCR ([PaddleOCR-VL-1.6](https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.6), phát hành 28/05/2026) |
| Dùng để làm gì | Chuyển trang tài liệu thành Markdown, bảng HTML, công thức, biểu đồ |
| Cấu hình đã chạy | PaddleOCR 3.7 trên PaddlePaddle 3.4 (bản cu129 cho card Blackwell), pipeline mặc định, backend mặc định của Paddle |
| License | Apache 2.0 (code và trọng số) |
| Tài nguyên | Đỉnh 12,7 GB GPU (trung vị 7,1 GB); khoảng 11 giây/trang. Tài liệu nói chạy qua vLLM chỉ khoảng 3–4 GB, chưa đo |
| Review | Nhà phát triển: TEDS 92,8 (bản 1.5) trên OmniDocBench v1.5 ([arXiv](https://arxiv.org/html/2601.21957)). Độc lập (LREC 2026): **tốt nhất với văn bản chữ dọc tiếng Nhật thật**, CER 20,1 ([arXiv 2511.15059](https://arxiv.org/html/2511.15059v1)). Chữ viết tay tiếng Nhật kém hơn Qwen3-VL-8B (0,61 so với 0,79, [JaWildText](https://arxiv.org/html/2603.27942v1)) |
| Điểm mạnh | Giữ dòng bảng trên file scan tốt nhất trong các công nghệ nhỏ; có bằng chứng độc lập về tiếng Nhật |
| Điểm yếu | Vượt GPU khi chạy mặc định; không có toạ độ từng ô; có lúc coi cả trang là hình rồi mất nội dung; đôi khi đọc chữ Hán thành dạng phồn thể hoặc giản thể |
| Vì sao thử | Đứng đầu benchmark chung; là lựa chọn thay YomiToku nếu không mua license |

### PP-StructureV3

Pipeline gồm nhiều model nhỏ của Baidu, ra bảng có toạ độ từng ô. **Đã loại.**

| Mục | Nội dung |
| --- | --- |
| Khái niệm | Chuỗi model: nhận bố cục → phân loại bảng kẻ / không kẻ → dò ô → dựng cấu trúc bảng → đọc chữ (PP-OCR) |
| Xuất xứ | Baidu, họ PaddleOCR ([tài liệu PP-StructureV3](https://www.paddleocr.ai/main/en/version3.x/pipeline_usage/PP-StructureV3.html)) |
| Dùng để làm gì | Phân tích trang tài liệu ra khối, bảng HTML kèm khung từng ô và chữ kèm khung |
| Cấu hình đã chạy | PaddleOCR 3.7, cấu hình mặc định, tắt đọc công thức; thử thêm bộ nhận dạng mới PP-OCRv6 |
| License | Apache 2.0 |
| Tài nguyên | 6,8 GB GPU (nhà phát triển: cấu hình mặc định đỉnh 14 GB, bản nhẹ 7–8,5 GB); khoảng 1,5 giây/trang |
| Review | Nhà phát triển: TEDS 81,7 trên OmniDocBench v1.5, thấp hơn PaddleOCR-VL |
| Điểm mạnh | Có toạ độ từng ô và độ tin cậy từng chữ; nhanh; tự xoay trang |
| Điểm yếu | Bộ nhận bố cục coi gần cả trang báo giá là một bảng rồi bỏ các bảng đúng bên trong; có lúc xuất HTML hỏng; đọc chữ Hán thành chữ Trung giản thể (8% chữ Hán; còn 1,8% với PP-OCRv6) |
| Vì sao thử | Đầu ra cùng loại với YomiToku (ô + toạ độ) nhưng license Apache |

### YomiToku

Bộ OCR và phân tích bố cục chuyên cho tiếng Nhật. **Đã loại** vì license, dù là công nghệ tốt nhất cho file scan trong các lần thử.

| Mục | Nội dung |
| --- | --- |
| Khái niệm | Các model dò chữ, đọc chữ (hơn 7.000 ký tự tiếng Nhật), nhận bố cục và dựng bảng, huấn luyện riêng cho tài liệu Nhật |
| Xuất xứ | MLism (Nhật), tác giả Kotaro Kinoshita ([kotaro-kinoshita/yomitoku](https://github.com/kotaro-kinoshita/yomitoku)) |
| Dùng để làm gì | OCR tiếng Nhật kể cả chữ dọc và viết tay; ra JSON có ô bảng (hàng, cột, ô gộp), toạ độ, độ tin cậy từng chữ |
| Cấu hình đã chạy | YomiToku 0.15.1, model chuẩn, GPU, ảnh 200 dpi |
| License | **CC BY-NC-SA 4.0 cho cả code lẫn trọng số.** Hướng dẫn chính thức ghi rõ dùng nội bộ vẫn tính là thương mại ([hướng dẫn](https://raw.githubusercontent.com/kotaro-kinoshita/yomitoku/main/docs/commercial_use_guideline.ja.md)). Muốn dùng phải mua: liên hệ MLism, hoặc bản trên [AWS Marketplace](https://aws.amazon.com/marketplace/pp/prodview-64qkuwrqi4lhi) (10 USD/giờ máy cộng phí SageMaker) |
| Tài nguyên | 2,6 GB GPU; khoảng 0,7 giây/trang; chạy lại ra kết quả y hệt |
| Review | Chỉ có lời tự công bố của nhà phát triển và một so sánh không chính thức; không có benchmark độc lập về bảng |
| Điểm mạnh | Đọc số trên file scan tốt nhất; nhẹ nhất, nhanh nhất; có toạ độ từng ô |
| Điểm yếu | License; bản miễn phí không tự xoay trang; có lúc coi cả trang là hình (nội dung vẫn có trong JSON nhưng không ra Markdown) |
| Vì sao thử | Chuyên tiếng Nhật; được thử miễn phí để chọn công nghệ (hướng dẫn license cho phép) |

### HunyuanOCR

Model OCR khoảng 1B của Tencent; chính là bộ OCR mà LocalAI (hệ thống công ty đang có) đang dùng. **Đã loại.**

| Mục | Nội dung |
| --- | --- |
| Khái niệm | VLM nhỏ đọc cả trang ảnh, ra Markdown với bảng HTML |
| Xuất xứ | Tencent ([tencent/HunyuanOCR](https://huggingface.co/tencent/HunyuanOCR)) |
| Dùng để làm gì | OCR cả trang tài liệu, trích thông tin |
| Cấu hình đã chạy | Bản v1.0 (bản LocalAI đang dùng) trên vLLM 0.32: fp16, giới hạn ngữ cảnh 6.144 token, giữ 0,4 GPU; ảnh 300 dpi ảnh xám; prompt của LocalAI (bỏ header và footer) |
| License | License riêng của Tencent, loại trừ EU, Anh, Hàn Quốc |
| Tài nguyên | 6,8 GB GPU (giữ sẵn); khoảng 14 giây/trang |
| Review | Không tìm thấy bằng chứng độc lập về tiếng Nhật |
| Điểm mạnh | Đọc chữ Hán rất chuẩn (0 chữ sai trên 10 file Estimate) |
| Điểm yếu | Cấu trúc bảng kém; trang dày bị cắt cụt vì giới hạn 6.144 token; prompt của LocalAI bỏ header, footer nên mất số. Repo đã lên bản mới nhận ảnh lớn hơn: nếu LocalAI tải lại model mà không đổi cấu hình thì sẽ lỗi |
| Vì sao thử | Là mốc của hệ thống công ty đang có; cần biết giải pháp mới hơn hay kém nó |

## Nhóm C: VLM lớn làm mốc so sánh

VLM (model đọc ảnh và hiểu ngôn ngữ) nhìn cả trang nên hiểu được nghĩa: ô nào là số lượng của hàng nào, khối nào là phí tháng. Đây là cách đọc tốt nhất đã thấy, nhưng cần 17–28 GB GPU, vượt giới hạn. Vì vậy hai model này chỉ dùng để biết giải pháp nhỏ đang kém mốc bao xa.

### Qwen3.6-27B / Qwen3.8-27B

VLM 27B của Alibaba, đọc ảnh trang thành các khối dữ liệu. **Mốc so sánh**, không dùng được vì vượt GPU.

| Mục | Nội dung |
| --- | --- |
| Khái niệm | Model ngôn ngữ 27B có khả năng đọc ảnh, có bước suy nghĩ (thinking) trước khi trả lời |
| Xuất xứ | Alibaba, nhóm Qwen ([Qwen3.6-27B](https://huggingface.co/Qwen/Qwen3.6-27B), [Qwen3.8-27B-FP8](https://huggingface.co/Qwen/Qwen3.8-27B-FP8)) |
| Dùng để làm gì | Đọc và hiểu tài liệu, trả lời câu hỏi về ảnh, trích thông tin có cấu trúc |
| Cấu hình đã chạy | Bản FP8 trên vLLM 0.32, máy thuê; ảnh 200 dpi; mỗi trang đọc 2 lần thành JSON các khối rồi so với nhau |
| License | Apache 2.0 |
| Tài nguyên | Khoảng 28 GB GPU; vài phút/trang (trang dày tới 8 phút) |
| Điểm mạnh | Đọc đủ 783/783 số trên 10 file Estimate; ghép đúng nhãn với giá trị trong biểu mẫu; thấy ô tích; hiểu bố cục hai bảng đặt cạnh nhau |
| Điểm yếu | Vượt giới hạn GPU nhiều lần; chậm; kết quả khác nhau giữa các lần chạy (cùng ảnh, cùng câu hỏi: tách đúng khối giá 6/9 file lần đầu, 4/9 lần sau); không tự biết khi mình sai |
| Vì sao thử | Là cách đọc đã dùng trước khi có giới hạn GPU; cho biết mức chất lượng cao nhất có thể đạt |

### Gemma 4 31B

VLM 31B của Google, chạy bản nén 4-bit. **Mốc so sánh** thứ hai.

| Mục | Nội dung |
| --- | --- |
| Khái niệm | Model ngôn ngữ 31B đọc được ảnh; bản QAT được huấn luyện sẵn để chạy ở 4-bit mà ít mất chất lượng |
| Xuất xứ | Google ([gemma-4-31B-it](https://huggingface.co/google/gemma-4-31B-it)) |
| Dùng để làm gì | Như Qwen: đọc và hiểu tài liệu từ ảnh |
| Cấu hình đã chạy | Bản QAT w4a16 trên vLLM, máy thuê; cùng câu hỏi và cách đọc 2 lần như Qwen; chỉ chạy trên 10 file Estimate |
| License | Apache 2.0 |
| Tài nguyên | Khoảng 17 GB GPU; vài phút/trang |
| Điểm mạnh | Gần bằng Qwen về số (1564/1566); ra cặp nhãn → giá trị rõ nhất với biểu mẫu |
| Điểm yếu | Vượt giới hạn GPU; giữ dòng bảng kém Qwen (347/422 so với 381/422) |
| Vì sao thử | Mốc thứ hai, khác nhà phát triển với Qwen; nhỏ hơn Qwen nhờ nén 4-bit |

## Đã xem xét nhưng không thử

Các công nghệ dưới đây bị loại ngay từ bước rà soát, chủ yếu vì license hoặc GPU.

| Công nghệ | Lý do không thử |
| --- | --- |
| Marker / Surya | Code Apache nhưng trọng số model chỉ miễn phí cho công ty dưới 5 triệu USD doanh thu hoặc vốn |
| PDF-Extract-Kit | License AGPL và dùng PyMuPDF |
| olmOCR 2 (7B) | Cần từ 12 GB GPU trở lên; thiên về tiếng Anh; không có toạ độ |
| Unstructured | Phụ thuộc poppler (GPL) và pikepdf (MPL) |
| Nougat | Trọng số license phi thương mại (NC) |
| DeepSeek-OCR | Đo độc lập cho thấy hỏng với chữ dọc tiếng Nhật (CER 182) |
| dots.ocr | License có điều khoản thêm, cần pháp lý xem |
| tabula-java | Cần Java; không trả toạ độ từng ô |
| GLM-OCR (1.3B, MIT) | Đạt tiêu chí nhưng chưa kịp thử; ứng viên cho lần sau |

## Cách đọc báo cáo này

- **Số dev:** mọi số đo trong báo cáo lấy từ 33 file đã soi kỹ (10 báo giá thật xuất từ Excel và 23 file thử nhiều mức khó). Chúng cho biết xu hướng, chưa phải chất lượng thật với file của công ty và ngành khác.
- **Review:** ghi rõ ai đo. Số của nhà phát triển thường có lợi cho họ; ví dụ OmniDocBench do chính nhóm MinerU duy trì. Đo độc lập đáng tin hơn nhưng hiếm, và hầu như không có cho báo giá tiếng Nhật.
- **Phiên bản:** các công nghệ này đổi rất nhanh (MinerU đổi license tháng 04/2026, HunyuanOCR đổi bản model gần đây). Thông tin đúng tại ngày ghi ở đầu trang.
- **Phần tiếp theo** (viết sau): kết quả đo chi tiết trên từng loại file, loại trang nào dùng công nghệ nào, và các việc còn lại trước khi đưa vào dùng thật.
