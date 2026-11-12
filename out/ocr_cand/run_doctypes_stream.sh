#!/bin/bash
# One file per type of the Notion "Document Type" page (out/ocr_cand/doctypes_picks.json; new files staged one per folder
# in out/ocr_cand/dt_in/NN, shortest first): LocalAI's chat and RAG code with HunyuanOCR, then with OvisOCR3 and
# LightOnOCR-3 1B in its place (same page images), as run_doctypes.sh. Two streams at once: HunyuanOCR on localai-vllm,
# and the candidates on their own server (one at a time: both do not fit next to localai-vllm). Chat and RAG of a file run
# together. Each file's output joins out/localai_hy/doctypes_{r1,ovis,lighton} and the /pdf screen as soon as it is done.
#   bash out/ocr_cand/run_doctypes_stream.sh [hy|cand]   (one stream only; both by default)
cd "$(dirname "$0")/../.."
M=~/models
collect() { flock out/ocr_cand/.collect.lock .venv/bin/python -m bench.collect_readers >/dev/null 2>&1; }
one() {  # tag folder target: chat and RAG of one staged file, then into out/localai_hy/<target>
  local run=dt_$1_$(basename $2)
  bash out/localai_hy/run_dir.sh $run $2 chat > out/localai_hy/$run.chat.log 2>&1 &
  bash out/localai_hy/run_dir.sh $run $2 rag > out/localai_hy/$run.rag.log 2>&1
  wait
  for mode in chat rag; do mkdir -p out/localai_hy/$3/$mode; cp -r out/localai_hy/$run/$mode/. out/localai_hy/$3/$mode/; done
  rm -rf out/localai_hy/$run
  echo "$(date +%H:%M) $1 $(ls $2)"; collect
}
serve() {  # name model-dir extra vllm args...
  local name=$1 dir=$2; shift 2
  docker rm -f ocr_ovis ocr_lighton1b >/dev/null 2>&1
  docker run -d --name $name --network localai_default --gpus all -p 127.0.0.1:8032:8000 -v $dir:/models/m:ro --ipc=host \
    vllm/vllm-openai:v0.32.0 --model /models/m --served-model-name m --gpu-memory-utilization 0.3 --max-num-seqs 2 "$@" >/dev/null
  until curl -sf 127.0.0.1:8032/v1/models >/dev/null; do
    docker ps -q -f name=$name | grep -q . || { echo "$name DIED"; docker logs $name 2>&1 | grep Error | tail -3; return 1; }
    sleep 5
  done
  echo "$name ready"
}
[ "$1" != cand ] && (for d in out/ocr_cand/dt_in/*/; do one hy ${d%/} doctypes_r1; done) &
[ "$1" != hy ] && (
  serve ocr_ovis $M/OvisOCR3 --limit-mm-per-prompt '{"image": 2}' --max-model-len 32768 \
    --mm-processor-kwargs '{"images_kwargs": {"min_pixels": 200704, "max_pixels": 8294400}}' &&
  export HY_SWAP=ovis HY_SWAP_URL=http://ocr_ovis:8000/v1 HY_SWAP_PROMPT="$(cat $M/OvisOCR3/prompts/document_markdown.txt)" &&
  for d in out/ocr_cand/dt_in/*/; do one ovis ${d%/} doctypes_ovis; done
  serve ocr_lighton1b $M/LightOnOCR-3-1B --limit-mm-per-prompt '{"image": 1}' --mm-processor-cache-gb 0 \
    --no-enable-prefix-caching --max-model-len 16384 &&
  export HY_SWAP=lighton HY_SWAP_URL=http://ocr_lighton1b:8000/v1 &&
  for d in out/ocr_cand/dt_in/*/; do one lighton ${d%/} doctypes_lighton; done
  docker rm -f ocr_ovis ocr_lighton1b >/dev/null 2>&1
) &
wait
collect
echo "all done"
