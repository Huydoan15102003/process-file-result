"""MinerU behind an OpenAI chat-completions endpoint, so LocalAI's reading code (in_container.py, HY_SWAP=lighton:
the request's image is passed on, the prompt is not used) can call it in HunyuanOCR's place. The page image LocalAI
sends goes to MinerU (standard tier, OCR mode, on this machine; one parser kept loaded); its markdown is the answer.
Runs with the MinerU venv:
    ~/venvs/mineru/bin/python out/localai_hy/mineru_openai.py <host> <port>
"""
import base64, json, os, sys, tempfile, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

os.environ.setdefault("MINERU_TELEMETRY_DISABLED", "1")
PARSER = None  # set in main: MinerU starts worker processes that import this file again


def image_of(body):
    for m in body["messages"]:
        for part in m["content"] if isinstance(m["content"], list) else []:
            if part.get("type") == "image_url":
                head, data = part["image_url"]["url"].split(",", 1)
                return base64.b64decode(data), ".png" if "png" in head else ".jpg"
    raise ValueError("no image")


class H(BaseHTTPRequestHandler):
    def do_GET(self):  # /v1/models
        self.reply({"object": "list", "data": [{"id": "m", "object": "model"}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        img, ext = image_of(body)
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / f"page{ext}"
            f.write_bytes(img)
            md = PARSER.parse(f).markdown()
        n = len(md)
        self.reply({"id": "mineru", "object": "chat.completion", "created": int(time.time()), "model": "m",
                    "choices": [{"index": 0, "message": {"role": "assistant", "content": md}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 0, "completion_tokens": n, "total_tokens": n}})

    def reply(self, obj):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)


if __name__ == "__main__":
    from mineru.parser import MinerUParser
    PARSER = MinerUParser(tier="standard", parse_mode="ocr", image_analysis=True)
    HTTPServer((sys.argv[1], int(sys.argv[2])), H).serve_forever()  # one request at a time
