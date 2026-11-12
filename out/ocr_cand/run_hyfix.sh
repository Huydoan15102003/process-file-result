#!/bin/bash
# Fixes for HunyuanOCR in LocalAI, one change each, on the 10 Estimate files + 50 dev manual pages (out/ocr_cand/hyfix_in/all),
# LocalAI's own chat and RAG code (out/localai_hy/in_container.py, HY_SWAP / HY_FIX); baseline = out/localai_hy/run1 and
# manual_dev_r1. Two servers at once: a second HunyuanOCR v1.0 server with LocalAI's flags but max-model-len 16384
# (ctx16k), and LocalAI's own localai-vllm for the call-side fixes. split and penalty act only on answers cut at the token
# limit and HunyuanOCR answers the same request the same way every time (seen in run1/run2), so they run on the files whose
# baseline had a cut page (hyfix_in/cut); every other page keeps its baseline answer.
#   bash out/ocr_cand/run_hyfix.sh
cd "$(dirname "$0")/../.."
both() {  # run folder: chat and RAG at once
  bash out/localai_hy/run_dir.sh $1 $2 chat > out/localai_hy/$1.chat.log 2>&1 &
  bash out/localai_hy/run_dir.sh $1 $2 rag > out/localai_hy/$1.rag.log 2>&1
  wait
  for m in chat rag; do .venv/bin/python out/ocr_cand/score.py localai:out/localai_hy/$1/$m 2>&1 | tail -1; done
}
docker rm -f ocr_hy16k >/dev/null 2>&1
docker run -d --name ocr_hy16k --network localai_default --gpus all -p 127.0.0.1:8033:8000 --ipc=host \
  -v ~/LocalAI/container_data/models/models--tencent--HunyuanOCR:/workspace/HunyuanOCR:ro vllm/vllm-openai:latest \
  /workspace/HunyuanOCR --host 0.0.0.0 --port 8000 --gpu-memory-utilization 0.35 --dtype float16 \
  --max-model-len 16384 --max-num-seqs 1 --trust-remote-code --enforce-eager >/dev/null
until curl -sf 127.0.0.1:8033/v1/models >/dev/null; do
  docker ps -q -f name=ocr_hy16k | grep -q . || { echo "ocr_hy16k DIED"; docker logs ocr_hy16k 2>&1 | grep Error | tail -3; exit 1; }
  sleep 5
done
echo "ocr_hy16k ready"
(HY_SWAP=hunyuan HY_SWAP_URL=http://ocr_hy16k:8000/v1 both hyfix_ctx16k out/ocr_cand/hyfix_in/all; docker rm -f ocr_hy16k >/dev/null) &
(
  HY_FIX=maxpx=2097152 both hyfix_px2m out/ocr_cand/hyfix_in/all  # half of HunyuanOCR v1.0's own 4,194,304-pixel cap
  HY_FIX=split both hyfix_split out/ocr_cand/hyfix_in/cut
  HY_FIX=penalty=1.05 both hyfix_penalty out/ocr_cand/hyfix_in/cut  # a common mild setting, not tuned
) &
wait
echo "all done"
