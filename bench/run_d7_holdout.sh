#!/bin/bash
# D7 on the unopened scan set (reports/d7_rubric.md): the pages of bench/d7_holdout_pages.txt, each as a one-page PDF,
# read once by HunyuanOCR (LocalAI as it is) and once by OvisOCR3 in its place, through LocalAI's RAG reading code
# (LocalAI renders the PDF to an image itself). Pages are not looked at here.
#   bash bench/run_d7_holdout.sh   -> out/d7h/in/<file>__p<N>.pdf, out/localai_hy/d7h_{hy,ovis}/rag/<file>__p<N>/{final.txt,calls.json}
set -e
cd "$(dirname "$0")/.."
IN=out/d7h/in
rm -rf $IN; mkdir -p $IN
# the pages of bench/d7_holdout_pages.txt (chosen from file names and page counts only)
grep -v '^#' bench/d7_holdout_pages.txt | while read stem pages; do
  for p in $pages; do pdfseparate -f $p -l $p "data/holdout_excel/scan/$stem.pdf" "$IN/${stem}__p$p.pdf"; done
done
M=$HOME/models
bash out/localai_hy/run_dir.sh d7h_hy $IN rag
HY_SWAP=ovis HY_SWAP_URL=http://ocr_ovis:8000/v1 HY_SWAP_PROMPT="$(cat $M/OvisOCR3/prompts/document_markdown.txt)" \
  bash out/localai_hy/run_dir.sh d7h_ovis $IN rag
