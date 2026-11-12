"""Sarashina2.2-OCR with Transformers, as its model card says (vLLM does not serve it): the page image alone, no prompt,
max_new_tokens 6000, greedy (temperature 0), top_p 0.95, repetition_penalty 1.2. Runs inside a container that has
transformers 4.57.1 (the card's version); pages are the PNGs that out/ocr_cand/run.py renders (200 dpi).
Writes <out>/<set>/<page>/raw.txt and page.md (no post-processing in the card) and <out>/meta.json, like run.py.

    python sarashina_in_container.py /models/m /in /out
"""
import json, sys, time
from pathlib import Path

import torch
from PIL import Image
from transformers import AutoModelForCausalLM, AutoProcessor, set_seed

model_dir, src, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
processor = AutoProcessor.from_pretrained(model_dir, trust_remote_code=True)
model = AutoModelForCausalLM.from_pretrained(model_dir, device_map="cuda", torch_dtype="auto", trust_remote_code=True)
set_seed(42)
meta_f = out / "meta.json"
meta = json.loads(meta_f.read_text(encoding="utf-8")) if meta_f.exists() else {}
for png, key in json.loads((src / "index.json").read_text(encoding="utf-8")).items():
    if key in meta:
        continue
    image = Image.open(src / png).convert("RGB")
    inputs = processor.apply_chat_template([{"role": "user", "content": [{"type": "image", "image": image}]}], tokenize=True,
                                           add_generation_prompt=True, return_dict=True, return_tensors="pt").to(model.device)
    t = time.time()
    with torch.inference_mode():
        ids = model.generate(**inputs, max_new_tokens=6000, temperature=0.0, top_p=0.95, repetition_penalty=1.2, use_cache=True)
    new = ids[0, inputs["input_ids"].shape[1]:]
    raw = processor.decode(new, skip_special_tokens=True)
    d = out / key
    d.mkdir(parents=True, exist_ok=True)
    (d / "raw.txt").write_text(raw, encoding="utf-8")
    (d / "page.md").write_text(raw, encoding="utf-8")
    meta[key] = {"finish": "length" if len(new) >= 6000 else "stop", "prompt_tokens": int(inputs["input_ids"].shape[1]),
                 "tokens": int(len(new)), "sec": round(time.time() - t, 1), "size": list(image.size)}
    meta_f.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(key, meta[key], flush=True)
