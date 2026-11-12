#!/bin/bash
# HunyuanOCR kept as LocalAI's reader, with the call-side changes proposed for LocalAI, through LocalAI's own chat and RAG
# code (out/localai_hy/in_container.py): a second HunyuanOCR v1.0 server with LocalAI's flags but max-model-len 16384,
# max_tokens 4096 on each request, and an answer cut at the limit asked again with repetition_penalty 1.1 (kept if it
# ends on its own). Run on the files whose baseline has a cut page (out/ocr_cand/e2e_in); HunyuanOCR answers the same
# request the same way, so every other page keeps its baseline answer (4096 is above every normal answer recorded).
#   bash out/ocr_cand/run_e2e.sh   -> out/localai_hy/e2e_hy_split
cd "$(dirname "$0")/../.."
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
export HY_SWAP=hunyuan HY_SWAP_URL=http://ocr_hy16k:8000/v1 HY_FIX=maxtok=4096,penalty=1.1,split
bash out/localai_hy/run_dir.sh e2e_hy_split out/ocr_cand/e2e_in_split chat > out/localai_hy/e2e_hy_split.chat.log 2>&1 &
bash out/localai_hy/run_dir.sh e2e_hy_split out/ocr_cand/e2e_in_split rag > out/localai_hy/e2e_hy_split.rag.log 2>&1
wait
docker rm -f ocr_hy16k >/dev/null
echo "DONE"
