#!/bin/bash
# MinerU in HunyuanOCR's place inside LocalAI's chat and RAG reading code (out/localai_hy/mineru_openai.py serving on
# the localai_default gateway), on the manual pages the other models were scored on: 50 dev manual pages, doc-type excerpts.
#   bash out/ocr_cand/run_mineru_localai.sh
cd "$(dirname "$0")/../.."
export HY_SWAP=lighton HY_SWAP_URL=http://172.20.0.1:8899/v1
one() {  # run folder target
  local run=mu2_$(basename $2)
  bash out/localai_hy/run_dir.sh $run $2 chat > out/localai_hy/$run.chat.log 2>&1 &
  bash out/localai_hy/run_dir.sh $run $2 rag > out/localai_hy/$run.rag.log 2>&1
  wait
  for mode in chat rag; do mkdir -p out/localai_hy/$3/$mode; cp -r out/localai_hy/$run/$mode/. out/localai_hy/$3/$mode/; done
  rm -rf out/localai_hy/$run
  echo "$(date +%H:%M) $2"
}
one x out/manual_dev/pages50 manual50_mineru_r1
for d in out/ocr_cand/dt_sub/*/ out/ocr_cand/dt_in/0[0-4]/; do one x ${d%/} doctypes_mineru; done
echo DONE
