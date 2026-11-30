#!/bin/bash
# D7 on the unopened scan set (reports/d7_rubric.md): every page of data/holdout_excel/scan/*.pdf as a one-page PDF,
# read once by HunyuanOCR (LocalAI as it is) and once by OvisOCR3 in its place, through LocalAI's RAG reading code
# (LocalAI renders the PDF to an image itself). Pages are not looked at here.
#   bash bench/run_d7_holdout.sh   -> out/d7h/in/<file>__p<N>.pdf, out/localai_hy/d7h_{hy,ovis}/rag/<file>__p<N>/{final.txt,calls.json}
set -e
cd "$(dirname "$0")/.."
IN=out/d7h/in
mkdir -p $IN
for f in data/holdout_excel/scan/*.pdf; do
  stem=$(basename "$f" .pdf)
  n=$(pdfinfo "$f" | awk '/^Pages/{print $2}')
  for p in $(seq 1 $n); do
    [ -f "$IN/${stem}__p$p.pdf" ] || pdfseparate -f $p -l $p "$f" "$IN/${stem}__p$p.pdf"
  done
done
M=$HOME/models
bash out/localai_hy/run_dir.sh d7h_hy $IN rag
HY_SWAP=ovis HY_SWAP_URL=http://ocr_ovis:8000/v1 HY_SWAP_PROMPT="$(cat $M/OvisOCR3/prompts/document_markdown.txt)" \
  bash out/localai_hy/run_dir.sh d7h_ovis $IN rag
