#!/bin/bash
# The edited LocalAI code (~/LocalAI, branch ocr-hunyuan-improve: chat/services/file_extractor.py,
# embedding/ai/utils_HunyanOCR.py) run inside LocalAI's containers without rebuilding them (in_container.py HY_PATCH),
# against a HunyuanOCR server with the branch's docker-compose flags (max-model-len 16384).
#   bash out/ocr_cand/run_localai_patch.sh <run name> <pdf folder>
cd "$(dirname "$0")/../.."
docker exec localai-chat mkdir -p /tmp/hy_patch; docker exec localai-embedding mkdir -p /tmp/hy_patch
docker cp ~/LocalAI/chat/services/file_extractor.py localai-chat:/tmp/hy_patch/file_extractor.py
docker cp ~/LocalAI/embedding/ai/utils_HunyanOCR.py localai-embedding:/tmp/hy_patch/utils_HunyanOCR.py
docker rm -f ocr_hy16k >/dev/null 2>&1
docker run -d --name ocr_hy16k --network localai_default --gpus all -p 127.0.0.1:8033:8000 --ipc=host \
  -v ~/LocalAI/container_data/models/models--tencent--HunyuanOCR:/workspace/HunyuanOCR:ro vllm/vllm-openai:latest \
  /workspace/HunyuanOCR --host 0.0.0.0 --port 8000 --gpu-memory-utilization 0.35 --dtype float16 \
  --max-model-len 16384 --max-num-seqs 1 --trust-remote-code --enforce-eager >/dev/null
until curl -sf 127.0.0.1:8033/v1/models >/dev/null; do
  docker ps -q -f name=ocr_hy16k | grep -q . || { echo "ocr_hy16k DIED"; exit 1; }
  sleep 5
done
export HY_SWAP=hunyuan HY_SWAP_URL=http://ocr_hy16k:8000/v1
HY_PATCH=services.file_extractor=/tmp/hy_patch/file_extractor.py bash out/localai_hy/run_dir.sh $1 $2 chat > out/localai_hy/$1.chat.log 2>&1 &
HY_PATCH=ai.utils_HunyanOCR=/tmp/hy_patch/utils_HunyanOCR.py bash out/localai_hy/run_dir.sh $1 $2 rag > out/localai_hy/$1.rag.log 2>&1
wait
docker rm -f ocr_hy16k >/dev/null
echo DONE
