#!/bin/bash
# OvisOCR3 and LightOnOCR-3 1B put in HunyuanOCR's place inside LocalAI's own chat and RAG code, on the doc_types files
# of out/doctypes_ui: same page images, same retry and clean_text as LocalAI; then refresh the /pdf screen.
# Each model is served on LocalAI's docker network, next to LocalAI's vLLM.
#   bash out/ocr_cand/run_doctypes.sh
cd "$(dirname "$0")/../.."
serve() {  # name model-dir gpu-share extra vllm args...
  local name=$1 dir=$2 share=$3; shift 3
  docker rm -f $name >/dev/null 2>&1
  docker run -d --name $name --network localai_default --gpus all -p 127.0.0.1:8032:8000 -v $dir:/models/m:ro --ipc=host \
    vllm/vllm-openai:v0.32.0 --model /models/m --served-model-name m --gpu-memory-utilization $share --max-num-seqs 1 "$@" >/dev/null
  until curl -sf 127.0.0.1:8032/v1/models >/dev/null; do
    docker ps -q -f name=$name | grep -q . || { echo "$name DIED"; docker logs $name 2>&1 | grep Error | tail -3; return 1; }
    sleep 5
  done
  echo "$name ready"
}
M=~/models
serve ocr_ovis $M/OvisOCR3 0.3 --limit-mm-per-prompt '{"image": 2}' --max-model-len 32768 \
  --mm-processor-kwargs '{"images_kwargs": {"min_pixels": 200704, "max_pixels": 8294400}}' &&
  HY_SWAP=ovis HY_SWAP_URL=http://ocr_ovis:8000/v1 HY_SWAP_PROMPT="$(cat $M/OvisOCR3/prompts/document_markdown.txt)" \
  bash out/localai_hy/run_dir.sh doctypes_ovis out/doctypes_ui 2>&1 | grep -E '^(chat|rag) '
docker rm -f ocr_ovis >/dev/null
serve ocr_lighton1b $M/LightOnOCR-3-1B 0.3 --limit-mm-per-prompt '{"image": 1}' --mm-processor-cache-gb 0 \
  --no-enable-prefix-caching --max-model-len 16384 &&
  HY_SWAP=lighton HY_SWAP_URL=http://ocr_lighton1b:8000/v1 bash out/localai_hy/run_dir.sh doctypes_lighton out/doctypes_ui 2>&1 | grep -E '^(chat|rag) '
docker rm -f ocr_lighton1b >/dev/null
.venv/bin/python -m bench.collect_readers > /dev/null
echo "all done"
