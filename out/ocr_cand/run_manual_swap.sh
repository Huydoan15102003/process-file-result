#!/bin/bash
# Same input as LocalAI's HunyuanOCR on 50 of the 200 sampled dev manual pages (HunyuanOCR: out/localai_hy/manual_dev_r1): OvisOCR3 and
# LightOnOCR-3 1B put in HunyuanOCR's place inside LocalAI's own chat and RAG code (same page images, same RAG retry and
# clean_text), scored with out/ocr_cand/score.py. One run of each (shortened at the user's request; LightOn samples, so
# one run is one draw). A run whose folder exists is skipped; one still running (run_dir.sh) is waited for.
#   bash out/ocr_cand/run_manual_swap.sh
cd "$(dirname "$0")/../.."
serve() {  # name model-dir gpu-share extra vllm args...
  local name=$1 dir=$2 share=$3; shift 3
  docker ps -q -f name=^$name$ | grep -q . && curl -sf 127.0.0.1:8032/v1/models >/dev/null && return 0
  docker rm -f ocr_ovis ocr_lighton1b >/dev/null 2>&1
  docker run -d --name $name --network localai_default --gpus all -p 127.0.0.1:8032:8000 -v $dir:/models/m:ro --ipc=host \
    vllm/vllm-openai:v0.32.0 --model /models/m --served-model-name m --gpu-memory-utilization $share --max-num-seqs 1 "$@" >/dev/null
  until curl -sf 127.0.0.1:8032/v1/models >/dev/null; do
    docker ps -q -f name=$name | grep -q . || { echo "$name DIED"; docker logs $name 2>&1 | grep Error | tail -3; return 1; }
    sleep 5
  done
  echo "$name ready"
}
M=~/models
PAGES=out/manual_dev/pages50  # every 4th page of out/manual_dev/pages.json (pages50.json)
run() {  # model run-number
  local m=$1 r=$2 dir=out/localai_hy/manual50_$1_r$2
  while pgrep -f "run_dir.sh manual50_" >/dev/null; do sleep 15; done
  if [ ! -d $dir ]; then
    if [ $m = ovis ]; then
      serve ocr_ovis $M/OvisOCR3 0.3 --limit-mm-per-prompt '{"image": 2}' --max-model-len 32768 \
        --mm-processor-kwargs '{"images_kwargs": {"min_pixels": 200704, "max_pixels": 8294400}}' || return
      HY_SWAP=ovis HY_SWAP_URL=http://ocr_ovis:8000/v1 HY_SWAP_PROMPT="$(cat $M/OvisOCR3/prompts/document_markdown.txt)" \
        bash out/localai_hy/run_dir.sh manual50_ovis_r$r $PAGES > out/localai_hy/manual50_ovis_r$r.log 2>&1
    else
      serve ocr_lighton1b $M/LightOnOCR-3-1B 0.3 --limit-mm-per-prompt '{"image": 1}' --mm-processor-cache-gb 0 \
        --no-enable-prefix-caching --max-model-len 16384 || return
      HY_SWAP=lighton HY_SWAP_URL=http://ocr_lighton1b:8000/v1 \
        bash out/localai_hy/run_dir.sh manual50_lighton_r$r $PAGES > out/localai_hy/manual50_lighton_r$r.log 2>&1
    fi
  fi
  for mode in chat rag; do .venv/bin/python out/ocr_cand/score.py localai:$dir/$mode 2>/dev/null; done
}
run ovis 1; run lighton 1
docker rm -f ocr_ovis ocr_lighton1b >/dev/null 2>&1
echo "all done"
