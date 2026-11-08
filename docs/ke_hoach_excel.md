# Kế hoạch Excel: từ IR đến báo giá trên dữ liệu chuẩn hoá (chờ duyệt)

Ngày: 2026-11-03. Gộp từ 4 vai (kiến trúc, AI/Data, nghiên cứu Vast.ai, phản biện). Bám slide `Step1_Research.pptx` (slide 6, 8, 9, 10). Người dùng đã chọn: **làm Excel trước**.

## 1. Vấn đề cần giải

- Parser Excel đã đọc đúng (ô khớp 100%). Cái còn thiếu là **slide 6 mục 2–4**: hiểu cấu trúc và quan hệ, chuẩn hoá, phân luồng master / rule / knowledge.
- Agent báo giá hiện cho LLM đọc ô thô, không dùng dữ liệu chuẩn hoá (trái slide 8). Kết quả thấp: 5b đạt 10/57; 5c thì 2/3 request hết context, 1/3 bịa tên file.
- Phân loại lỗi đã đo: phần lớn do **thiết kế tác vụ / tool**, không phải do model:
  - bắt LLM vẽ vùng bảng;
  - địa chỉ ô viết tự do;
  - mảng quy tắc để tuỳ chọn;
  - để model tự đi tìm file.

  Đổi model to hơn thì các lỗi này vẫn còn.

## 2. Nguyên tắc thiết kế

1. **LLM không vẽ lại vùng bảng.** Khối của parser là đơn vị làm việc. LLM chỉ chọn trong danh sách do code dựng; id, số dòng, chữ cột đều là enum trong JSON schema.
2. **Code làm trước, LLM lấp chỗ trống.** Code tự làm: kiểu cột, dòng tổng có `SUM` đúng vùng, rule gắn qua ※ / comment.
3. Mọi kết luận của LLM kèm `quote` có thật trong ô. Code kiểm; sai thì gửi lại 1 lần; vẫn sai thì gắn cờ `uncertain`, không chặn pipeline.
4. **Bỏ vòng tool ở E4.** Code tìm ứng viên, LLM chọn trong 1 lần gọi đơn. Lý do: vòng tool hiện tắt thinking ở cả gpt-oss lẫn Qwen (`chat_json_final`), còn lần gọi đơn thì giữ được thinking cùng JSON schema (đã thấy ở 5c).
5. Trạng thái giá trị trong PoC: `certain / inferred / uncertain / conflict`. E4 tính tiền bằng `certain`; dùng `inferred` kèm "要確認"; không tính bằng `uncertain` / `conflict`, chỉ nêu lý do.
6. Không luật riêng cho file, từ ngành vào `config/<domain>/`, đáp án chỉ dùng trong `bench/`. Mỗi mốc test 1 case, chạy 1 lần. Kết quả LLM được cache theo `input_hash` để không gọi lại.

## 3. Module (bản tối giản cho PoC)

| File | Việc |
|---|---|
| `store/load.py` | E1: IR → file JSON chuẩn hoá `out/store/<file>.json` (khối, cột, dòng, giá trị gốc + chuẩn hoá, trạng thái, cờ A, câu chữ ngoài bảng) + bản đọc `.txt`. **Chưa dùng DB** (người dùng chốt 2026-11-03: lưu file trước để xem chạy thế nào) |
| `store/classify.py` | E2: thẻ khối, gọi LLM, code kiểm, thao tác sửa khối (nối / tách / đặt header / đọc thành form) |
| `store/rules.py` | E3: gom câu quy tắc (cả tiếng Anh, không dựa regex ※), gắn phạm vi theo bậc |
| `store/relations.py` | E3: `same_key`, `formula_ref`, `note_ref`; cờ B `total_mismatch`, `key_conflict`, `key_dangling`, `expired` |
| `store/query.py` | Cho E4: `overview`, `search_items`, `get_record`, `rules_for`, `prices`, `band_lookup`, `cite` |
| `agent/estimate_store.py` | E4: T4.1–T4.4. LLM viết báo giá dưới dạng biểu thức; code kiểm nguồn của từng số rồi tính |
| `bench/eval_store.py` | Chấm với đáp án, tách khỏi `store/` |

**Để sau PoC:** ghi nhớ quyết định admin theo `block_fp`/locator, CLI review, cờ `superseded`/`doc_ref`, trạng thái `approved/rejected`. Trong PoC chỉ chứng minh ghi nhớ được bằng 1 test nhỏ.

## 4. Tác vụ LLM

| Tác vụ | Một lần gọi cho | LLM thấy | LLM trả | Code kiểm |
|---|---|---|---|---|
| E2 khối | mỗi khối | ≤25 dòng đầu + 5 dòng cuối, thống kê kiểu theo cột, dòng ứng viên header / tổng | luồng (`master/record/form/rule/knowledge/meta/ignore`), header_rows, vai trò cột, loại dòng ứng viên, thao tác sửa khối | header nằm trong khối; `price`/`quantity` ≥60–80% là số; `key` gần như duy nhất; tổng khớp; sửa khối hợp lệ |
| E2 quy tắc | mỗi câu còn lại sau bậc 1–5 của code | 1 câu + danh sách khối của file (1 dòng mỗi khối) | phạm vi + `anchor_quote` | `anchor_quote` có cả trong câu và trong đích |
| T4.1 nhu cầu | 1 request | email + danh mục khối master | items / implied / unclear, đều có quote | quote có trong email; số lượng parse từ quote |
| T4.2 chọn bản ghi | mỗi mục | ≤15 ứng viên code tìm | id hoặc `none` + cột thiếu | id có trong danh sách; giá do code lấy; kết quả là `inferred` |
| T4.3 áp quy tắc | lô ≤8 quy tắc | quy tắc code gom theo record → bảng → sheet → file | `applies` (yes/no/need_info) **bắt buộc cho từng quy tắc**, effect, quote | quote có thật; số khớp ô; `exclusive_with` chặn cộng dồn |
| T4.4 câu hỏi | 1 | báo giá code đã tính + mục mở | câu hỏi tiếng Nhật gắn dòng | bỏ câu hỏi về trường đã có |

Mỗi lần gọi nằm trong khoảng 3–12k token; một báo giá cần khoảng 10–18 lần gọi. Thinking bắt buộc ở T4.1 và T4.3.

## 5. Mốc

| Mốc | Làm gì | Case | Đạt khi | Thuê GPU |
|---|---|---|---|---|
| M0 | Khung báo cáo 5 mục (slide 9); rubric viết **trước** khi chạy | – | có mẫu + rubric cất riêng | Không |
| M1 = E1 | IR → JSON chuẩn hoá: normalize, status, cờ A (không LLM) | kintai `料金表_クロノ勤怠Cloud_2026年度.xlsx` | mọi ô IR có mặt trong JSON (0 ô mất); raw khớp 100%; 0 float; 100% có ô gốc; cờ trong JSON = `flags.flags()` | Không |
| M2 = E2 | Mỗi khối 1 lần gọi + quy tắc còn lại; Gemma 4 31B | cùng file | luồng + key/price đúng; **đề xuất sai mà không có cờ = 0** | **Có** (Gemma) |
| M3 = E3 | Gắn quy tắc, quan hệ, cờ B với `as_of` cố định | bộ kintai (4 xlsx), 1 lượt | ※ gắn đủ; mã báo giá cũ nối được với bảng giá; campaign hết hạn có cờ; đếm bắt / thừa / sai không cờ | Không |
| M4 = E4 | Báo giá trên kho (T4.1–T4.4) | (a) `request_03_midori_unyu` (không mù, để so với 5b: 4/20); (b) email 北斗物流 + xlsx sales (gần mù) | (a) tăng so với 4/20; (b) theo rubric | Không |
| M5 | Thuê Gemma 4 31B FP8 trên RTX PRO 5000; kiểm 5 phút (VRAM, thinking + schema + enum); chạy lại M2 và M4(b) | như trên | tăng ≥15 điểm % so với mốc | **Có**, ~4–5 giờ, ~$3–4 |
| M6 = E5 | Tái dùng trên `hr/` (4 xlsx còn mù), không sửa schema hay luật; viết báo cáo | `hr/` | tỷ lệ luồng / vai trò / quy tắc đúng; báo cáo đủ 5 mục | Tuỳ M5 |

**Case đã dùng, không còn mù:** kintai `料金表`, `request_03_midori_unyu`, sales `価格表_v3.2` (đã chấm ở lớp parser). **Còn mù:** 4 xlsx của `hr/`, và email báo giá 北斗物流 (chưa dùng cho báo giá).

## 6. LLM trên Vast.ai: Gemma 4 trên 1 × RTX PRO 5000

Người dùng chốt ngày 2026-11-03: dùng **Gemma**, thuê tối đa **RTX PRO 5000**. Nguồn: nghiên cứu web cùng ngày. Giá lấy từ API offer công khai của Vast; chạy lại `scratchpad/vq3.py` ngay trước khi thuê. Tốc độ là ước tính, chưa đo.

**GPU:** RTX PRO 5000 Blackwell bản **48GB** (SM120, băng thông Vast đo được ~1.059 GB/s).
- On-demand: thấp nhất $0,62, trung vị $0,71/giờ; trung vị ~$0,74 khi lọc độ tin cậy ≥0,98. Có 20 offer.
- Bản 72GB hiếm (3 offer) và mạng chậm: không chọn.

**License:** Gemma 4 là **Apache-2.0**; trang license là văn bản Apache, không kèm Gemma Terms of Use. Các checkpoint RedHatAI cũng ghi Apache-2.0.

Người dùng ưu tiên **độ chính xác** hơn tốc độ (2026-11-03), nên chọn bản **31B dense** làm chính.

| | Cấu hình chính | Dự phòng 1 | Dự phòng 2 (nhanh) |
|---|---|---|---|
| Model | `RedHatAI/gemma-4-31B-it-FP8-dynamic` (33,3GB) | `google/gemma-4-31B-it-qat-w4a16-ct` (QAT, 23,3GB) | `RedHatAI/gemma-4-26B-A4B-it-FP8-dynamic` (MoE, 28,6GB) |
| Context / số request | 32k / 1 | 64k / 2 | 64k / 2 |
| VRAM (ước tính) | ~40–41GB (33,3 + KV ~3,5 + overhead 3–4) | ~40GB | ~36GB |
| Tiếng Nhật (Swallow) | 0,675 | 0,675 (bản gốc; QAT gần bằng, chưa đo) | 0,646 |
| Tốc độ (ước tính) | ~22–30 tok/s; 40–60 nếu có MTP | 28–38; 50–80 nếu có MTP | 70–110 |
| Khi dùng | mặc định | nếu bản FP8 bị OOM hoặc không chạy trên SM120 | chỉ khi cần chạy nhanh để thử |

So sánh: gpt-oss-20b hiện tại đạt 0,521 ở Swallow.

- Context 32k đủ cho mỗi lần gọi (prompt ≤12k + thinking ≤16k + output ≤1k).
- **Không** dùng `--kv-cache-dtype fp8`, để giữ độ chính xác.

```
VLLM_MODEL=RedHatAI/gemma-4-31B-it-FP8-dynamic
VLLM_ARGS=--max-model-len 32768 --max-num-seqs 1 --gpu-memory-utilization 0.92 --language-model-only \
  --reasoning-parser gemma4 \
  --speculative-config {"model":"google/gemma-4-31B-it-assistant","num_speculative_tokens":4}
```

- Ghim image `vllm/vllm-openai:v0.32.0`.
- **Tránh** checkpoint FP8-block và lượng tử hoá online: block-FP8 đang crash trên SM12x.
- Nếu FP8-dynamic không chạy được thì dùng `RedHatAI/gemma-4-26B-A4B-it-NVFP4` (4-bit; recipe vLLM không khuyên dùng 4-bit cho 26B-A4B).
- Đo cả khi bật và khi tắt MTP, vì có báo cáo MTP bị chậm đi.

**Thinking với JSON schema:**
- Bật bằng `chat_template_kwargs: {"enable_thinking": true}`. Gemma không có mức low/medium/high.
- Grammar chỉ áp dụng sau phần thinking, nên không khoá thinking.
- Lỗi còn mở: vLLM #50938, chữ in trước tag thinking lọt vào `content` và làm hỏng JSON. Người báo gặp khi prompt khoảng 68k; với prompt ngắn họ không tái hiện được.

**Sửa `llm/__init__.py`:**
- Thêm nhánh `GEMMA`.
- Thinking bật thì dùng sampling theo model card: `temperature=1.0, top_p=0.95, top_k=64` (không dùng `QWEN_THINKING`). Thinking tắt thì giữ temperature 0.
- Khi `json.loads` lỗi: parse từ dấu `{` đầu tiên và ghi `meta["preamble"]`, không sửa ngầm.
- `max_tokens` 8–16k cho tác vụ có thinking; kiểm `finish_reason == "length"`.
- Không đưa thinking của lượt trước vào `messages`.
- Sửa nhãn trong `llm/check.py`.

**Chi phí M5:** 31B chậm nên tính khoảng 4–5 giờ × ~$0,7 ≈ **$3–4**. Tải trọng số 33,3GB cộng image ~11GB mất khoảng 10–12 phút với host ≥500 Mbps. Một báo giá (10–18 lần gọi) có thể mất 15–30 phút.

## 7. Rủi ro

- **Guided decoding có thể khoá phần thinking của Qwen.** Phải kiểm bằng 1 lần gọi trước khi chạy thật.
- **Enum lớn có thể làm grammar chậm.** Giới hạn khoảng 50 giá trị mỗi enum.
- **Lỗi E2 lan sang E4.** Đo E4 trên kho chưa duyệt. Nếu giả lập admin bằng đáp án thì ghi rõ trong báo cáo.
- **T4.2 ép chọn có thể biến "hỏi lại đúng" thành "chọn sai".** Vì vậy mọi lựa chọn của T4.2 đều là `inferred`.
- **Tìm kiếm tiếng Nhật kém trông giống lỗi model.** Phải đo riêng tỷ lệ ứng viên đúng nằm trong top-k.
- **Quy tắc của sales nằm cả trong docx** (`導入条件・構成ガイド_第4版.docx`). Kho chỉ có Excel thì M4(b) sẽ thiếu quy tắc.
- **Máy Vast là của bên thứ ba.** Dữ liệu PoC là giả lập nên chấp nhận được; dữ liệu thật thì không. Xoá instance sau khi chạy.
- **Ở mức `store/` chưa nhận CSV.** Schema nên nhận CSV như một khối bảng đơn để thử tái dùng về sau.

## 8. Đã chốt (2026-11-03)

1. LLM: Gemma 4 **31B** (ưu tiên chính xác) trên 1 × RTX PRO 5000 48GB (mục 6).
2. Khoá phiên bản bằng **commit git cục bộ** (không push) trước mỗi lần đo.
3. **Tạm thời chỉ làm Excel.** Chưa đưa docx quy tắc vào kho; M4(b) ghi rõ là thiếu quy tắc ngoài Excel.

4. **Chưa dùng DB.** Dữ liệu chuẩn hoá lưu ở file JSON; DB chỉ xét lại khi cần ghép nhiều file (M3).

5. **Không dùng gpt-oss nữa.** M2–M5 chạy trên Gemma 4 thuê ở Vast (`deploy/vast_gemma.md`). Mốc so sánh với gpt-oss chỉ còn là các kết quả cũ (5b: 10/57; 5c).
6. Cấu hình server và token để trong `llm.env` (git bỏ qua; mẫu ở `llm.env.example`).
