# Gemma 4 trên Vast.ai (1 × RTX PRO 5000 48GB)

Cấu hình chốt ngày 2026-11-03 (chi tiết, nguồn và giá: `docs/ke_hoach_excel.md` mục 6). Ưu tiên độ chính xác.

## 1. Template vLLM

Image: `vllm/vllm-openai:v0.32.0` (template của Vast: `vastai/vllm_v0.32.0-cuda-13.0`). Disk **60 GB**: 33,3 GB model chính, cộng chỗ cho bản dự phòng 23,3 GB nếu phải đổi model trên cùng máy. Image không tính vào disk. Disk đặt lúc thuê ("Disk Space To Allocate" ở trang Search, mặc định 24 GB là không đủ) và không đổi được sau khi đã thuê. Không cần HF token (repo không bị khoá).

| | `VLLM_MODEL` | `VLLM_ARGS` |
|---|---|---|
| **Chính** | `RedHatAI/gemma-4-31B-it-FP8-dynamic` | `--max-model-len 32768 --max-num-seqs 1 --gpu-memory-utilization 0.92 --language-model-only --reasoning-parser gemma4` |
| Dự phòng 1 (FP8 bị OOM hoặc không chạy trên SM120) | `google/gemma-4-31B-it-qat-w4a16-ct` | `--max-model-len 65536 --max-num-seqs 2 --gpu-memory-utilization 0.90 --language-model-only --reasoning-parser gemma4` |
| Dự phòng 2 (nhanh, kém chính xác hơn) | `RedHatAI/gemma-4-26B-A4B-it-FP8-dynamic` | như dự phòng 1 |

- **Bắt buộc** cấm khoảng trắng tự do trong JSON. Nếu không, model có thể in khoảng trắng tới hết token (vLLM #38696). vLLM 0.32 chỉ nhận tùy chọn này khi khởi động, bỏ qua nếu gửi trong từng request. Cờ có JSON bên trong, nên ghi vào cuối `/etc/vllm-args.conf` rồi chạy `supervisorctl restart vllm`:
  `--structured-outputs-config '{"backend":"xgrammar","disable_any_whitespace":true}'`
  - `supervisorctl restart vllm` có thể không tắt được tiến trình cũ. Khi đó tiến trình mới báo `Address already in use` và server cũ (chưa có cờ) vẫn chạy. Kiểm tra bằng `ps -eo pid,lstart,args | grep "[v]llm serve"`: nếu còn tiến trình cũ thì `supervisorctl stop vllm`, `kill <pid>`, rồi `supervisorctl start vllm`.
  - Kiểm tra: xin model viết JSON có nhiều xuống dòng; kết quả phải liền, không có khoảng trắng (đã thử 2026-11-03).
- **Không** dùng checkpoint FP8-block và lượng tử hoá online: block-FP8 đang crash trên SM12x.
- **Không** dùng `--kv-cache-dtype fp8`, để giữ độ chính xác.
- **MTP** (tăng tốc) chỉ thêm khi bản cơ bản đã chạy, vì cờ có JSON bên trong:
  `--speculative-config {"model":"google/gemma-4-31B-it-assistant","num_speculative_tokens":4}`

## 2. Chọn máy

- GPU: RTX PRO 5000 **48GB**, số lượng 1.
- Loại thuê: **On-demand**.
- Lọc: Verified; reliability ≥ 98%; download ≥ 500 Mbps.
- Giá khoảng $0,62–0,74/giờ; kiểm lại ngay trước khi thuê.

## 3. Nối code vào máy

1. Đợi log báo server đã sẵn sàng (`Application startup complete`). Nếu gặp `CUDA out of memory` hoặc lỗi kernel, đổi sang dự phòng 1.
2. Copy `llm.env.example` thành `llm.env`, rồi điền:
   - `IP:PORT`: cổng ngoài trỏ vào 8000;
   - `LLM_API_KEY`: `OPEN_BUTTON_TOKEN` của máy;
   - `LLM_MODEL`: đổi nếu dùng bản dự phòng.
3. Kiểm (1 lần gọi): `.venv/bin/python -m llm.check`
   - Phải ra `total 41000`.
   - Thinking phải có ký tự.
   - Không có dòng `preamble`.
   - Ghi lại tốc độ token/giây.
4. Chạy việc thật, ví dụ M2: `.venv/bin/python -m store.classify "data/raw/kintai_ja/料金表_クロノ勤怠Cloud_2026年度.xlsx"`

## 4. Sau khi dùng

**Destroy** instance, không chỉ Stop, vì máy đã Stop vẫn tính tiền disk. Sau đó xoá token trong `llm.env`.
