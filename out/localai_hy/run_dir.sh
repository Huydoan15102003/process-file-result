#!/bin/bash
# Run LocalAI's chat and RAG reading code (in_container.py) on every PDF of a folder, results to out/localai_hy/<run>/
#   bash out/localai_hy/run_dir.sh <run name> <pdf folder> [chat|rag]
# HY_SWAP=ovis|lighton HY_SWAP_URL=http://<server on localai_default>:8000/v1: another model in HunyuanOCR's place (in_container.py)
set -e
cd "$(dirname "$0")/../.."
RUN=$1; SRC=$(realpath "$2"); ONLY=${3:-}
for c in localai-chat:/app:chat localai-embedding:/workspace:rag; do
  IFS=: read name wd mode <<< "$c"
  [ -n "$ONLY" ] && [ "$ONLY" != "$mode" ] && continue
  T=/tmp/hy_${RUN//\//_}  # one folder per run, so runs can share a container
  docker exec $name rm -rf $T; docker exec $name mkdir -p $T/in
  docker cp "$SRC/." "$name:$T/in/"
  docker exec -i -e HY_SWAP -e HY_SWAP_URL -e HY_SWAP_PROMPT -e HY_FIX -e HY_PATCH -w $wd $name sh -c 'python - '$mode' '$T'/out '$T'/in/*.pdf' < out/localai_hy/in_container.py
  mkdir -p out/localai_hy/$RUN; docker cp $name:$T/out/$mode out/localai_hy/$RUN/; docker exec $name rm -rf $T
done
