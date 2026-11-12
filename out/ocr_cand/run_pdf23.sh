#!/bin/bash
# Every candidate and LocalAI's own HunyuanOCR on the PDF test set of the /pdf screen (22 files, 37 pages), one GPU:
# LocalAI's vLLM next to the small models, then Sarashina, then LightOnOCR-3 4B alone. Then score and refresh the screen.
#   bash out/ocr_cand/run_pdf23.sh <flat folder of the 22 PDFs>
cd "$(dirname "$0")/../.."
SRC=$1
serve() {  # name port model-dir gpu-share extra vllm args...
  local name=$1 port=$2 dir=$3 share=$4; shift 4
  docker rm -f $name >/dev/null 2>&1
  docker run -d --name $name --gpus all -p 127.0.0.1:$port:8000 -v $dir:/models/m:ro --ipc=host vllm/vllm-openai:v0.32.0 \
    --model /models/m --served-model-name m --gpu-memory-utilization $share --max-num-seqs 1 "$@" >/dev/null
  until curl -sf 127.0.0.1:$port/v1/models >/dev/null; do
    docker ps -q -f name=$name | grep -q . || { echo "$name DIED"; docker logs $name 2>&1 | grep Error | tail -3; return 1; }
    sleep 5
  done
  echo "$name ready"
}
docker start localai-vllm >/dev/null
until docker exec localai-chat python -c "import urllib.request as u;u.urlopen('http://vllm:8000/v1/models',timeout=3)" 2>/dev/null; do sleep 5; done
echo "localai-vllm ready"
bash out/localai_hy/run_dir.sh pdf23_r1 "$SRC" 2>&1 | grep -E '^(chat|rag) ' > out/localai_hy/pdf23_r1.log &
LOCALAI=$!
M=~/models
serve ocr_ovis 8032 $M/OvisOCR3 0.3 --limit-mm-per-prompt '{"image": 2}' --max-model-len 32768 \
  --mm-processor-kwargs '{"images_kwargs": {"min_pixels": 200704, "max_pixels": 8294400}}' &&
  .venv/bin/python out/ocr_cand/run.py ovis out/ocr_cand/ovis_r1 --only pdf23 >> out/ocr_cand/ovis_r1.log 2>&1
docker rm -f ocr_ovis >/dev/null
serve ocr_xiaomi 8032 $M/Xiaomi-OCR-0 0.3 --max-model-len 16384 &&
  .venv/bin/python out/ocr_cand/run.py xiaomi out/ocr_cand/xiaomi_r1 --only pdf23 >> out/ocr_cand/xiaomi_manual.log 2>&1
docker rm -f ocr_xiaomi >/dev/null
serve ocr_lighton1b 8032 $M/LightOnOCR-3-1B 0.3 --limit-mm-per-prompt '{"image": 1}' --mm-processor-cache-gb 0 \
  --no-enable-prefix-caching --max-model-len 16384 &&
  .venv/bin/python out/ocr_cand/run.py lighton out/ocr_cand/lighton1b_r1 --only pdf23 >> out/ocr_cand/lighton1b_r1.log 2>&1
docker rm -f ocr_lighton1b >/dev/null
wait $LOCALAI
docker stop localai-vllm >/dev/null
echo "localai done"
docker rm -f ocr_sarashina >/dev/null 2>&1
docker run --name ocr_sarashina --gpus all --ipc=host --entrypoint bash -v $M/sarashina2.2-ocr:/models/m:ro \
  -v "$PWD/out/ocr_cand/sarashina_in_pdf23":/in:ro -v "$PWD/out/ocr_cand/sarashina_r1":/out \
  -v "$PWD/out/ocr_cand/sarashina_in_container.py":/run.py:ro vllm/vllm-openai:v0.32.0 \
  -c 'pip install -q "transformers==4.57.1" protobuf sentencepiece accelerate >/dev/null 2>&1; python3 /run.py /models/m /in /out' 2>&1 \
  | grep -E '^pdf23/|Error' | tail -3
docker rm -f ocr_sarashina >/dev/null
serve ocr_lighton4b 8033 $M/LightOnOCR-3-4B 0.75 --limit-mm-per-prompt '{"image": 1}' --mm-processor-cache-gb 0 \
  --no-enable-prefix-caching --default-chat-template-kwargs '{"enable_thinking": false}' --max-model-len 16384 &&
  .venv/bin/python out/ocr_cand/run.py lighton4b out/ocr_cand/lighton4b_r1 --port 8033 --only pdf23 >> out/ocr_cand/lighton4b_r1.log 2>&1
docker rm -f ocr_lighton4b >/dev/null
for r in out/ocr_cand/{ovis,xiaomi,lighton1b,lighton4b,sarashina}_r1 localai:out/localai_hy/pdf23_r1/chat localai:out/localai_hy/pdf23_r1/rag; do
  .venv/bin/python out/ocr_cand/score.py $r
done
.venv/bin/python -m bench.collect_readers > /dev/null
echo "all done"
