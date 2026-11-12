#!/bin/bash
# Run LocalAI's chat and RAG reading code (in_container.py) on the 10 Estimate files, results to out/localai_hy/<run>/
#   bash out/localai_hy/run.sh <run name>
set -e
cd "$(dirname "$0")/../.."
RUN=$1; SRC=~/Downloads/estimate10_src
for c in localai-chat:/app:chat localai-embedding:/workspace:rag; do
  IFS=: read name wd mode <<< "$c"
  docker exec $name rm -rf /tmp/hy_in /tmp/hy_out; docker exec $name mkdir -p /tmp/hy_in
  for f in "$SRC"/*.pdf; do docker cp "$f" "$name:/tmp/hy_in/"; done
  docker exec -i -w $wd $name sh -c 'python - '$mode' /tmp/hy_out /tmp/hy_in/*.pdf' < out/localai_hy/in_container.py
  mkdir -p out/localai_hy/$RUN; docker cp $name:/tmp/hy_out/$mode out/localai_hy/$RUN/
done
