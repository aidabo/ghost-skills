#!/usr/bin/env python3
"""DashScope helper for event-photo videos (stills, image-to-video, image edit).

The API key is read inside this script, from DASHSCOPE_API_KEY / QWEN_API_KEY in the
environment or from the env files given with --env-file (or DASHSCOPE_ENV_FILES,
colon-separated). The key is never printed, logged or written anywhere.

Every real call is billed. --dry-run prints what would be sent (no images, no key).

  ds.py [--env-file F]... image --prompt P.txt --size 1664*928 --out still.png REF.jpg [REF2.jpg ...] [--neg-file N.txt]
  ds.py [--env-file F]... i2v   --prompt P.txt --frame still.png --duration 5 --out clip.mp4 [--neg-file N.txt] [--resolution 720P]
  ds.py [--env-file F]... edit  --prompt P.txt --base masked.jpg --out filled.png [--model wan2.5-i2i-preview]
"""
import argparse
import base64
import json
import mimetypes
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

KEY_NAMES = ("DASHSCOPE_API_KEY", "QWEN_API_KEY")
DEFAULT_BASE = "https://dashscope-intl.aliyuncs.com/api/v1"  # Singapore

IMAGE_NEG = ("text, logo, watermark, different person, distorted face, extra fingers, deformed hands, "
             "third person, extra people")
VIDEO_NEG = ("talking, speaking, mouth moving, lip sync, open mouth wide, text, subtitles, logo, watermark, "
             "face distortion, face morphing, identity change, swapped faces, third person, extra people, "
             "younger face, extra fingers, deformed hands, flicker, jitter, blurry face")

_key_cache = None


def api_key(env_files):
    global _key_cache
    if _key_cache:
        return _key_cache
    for name in KEY_NAMES:
        if os.environ.get(name):
            _key_cache = os.environ[name]
            return _key_cache
    for path in env_files:
        try:
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if line.startswith("export "):
                        line = line[7:].lstrip()
                    for name in KEY_NAMES:
                        if line.startswith(name + "="):
                            value = line.split("=", 1)[1].strip().strip('"').strip("'")
                            if value:
                                _key_cache = value
                                return value
        except FileNotFoundError:
            continue
    sys.exit("no DashScope key: set DASHSCOPE_API_KEY or pass --env-file (the value is never printed)")


def read_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read().strip()


def data_url(path):
    mime = mimetypes.guess_type(path)[0] or "image/jpeg"
    with open(path, "rb") as fh:
        return f"data:{mime};base64," + base64.b64encode(fh.read()).decode()


def check_api_base(url):
    """The API key goes to this URL, so only DashScope's own hosts are allowed."""
    parts = urllib.parse.urlsplit(url)
    host = (parts.hostname or "").lower()
    if parts.scheme != "https" or not re.fullmatch(r"dashscope(-[a-z0-9]+)?\.aliyuncs\.com", host):
        sys.exit(f"--api-base must be a DashScope https endpoint (dashscope*.aliyuncs.com), got host {host or '?'}")
    return url


class Client:
    def __init__(self, base, env_files):
        self.base = base.rstrip("/")
        self.env_files = env_files

    def call(self, path, body=None, headers=None, method=None):
        h = {"Authorization": "Bearer " + api_key(self.env_files), "Content-Type": "application/json"}
        h.update(headers or {})
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, headers=h, method=method)
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as err:
            text = err.read().decode(errors="replace")
            try:
                j = json.loads(text)
                sys.exit(f"HTTP {err.code} {j.get('code')} {str(j.get('message'))[:200]}")
            except ValueError:
                sys.exit(f"HTTP {err.code}")

    def poll(self, task_id, interval, limit):
        t0 = time.time()
        while True:
            time.sleep(interval)
            out = self.call("/tasks/" + task_id, method="GET").get("output", {})
            status = out.get("task_status")
            if status == "SUCCEEDED":
                return out, time.time() - t0
            if status in ("FAILED", "CANCELED", "UNKNOWN"):
                sys.exit(f"task {status} {out.get('code')} {str(out.get('message'))[:200]}")
            if time.time() - t0 > limit:
                sys.exit("timeout (the task may still run and be billed)")


def download(url, out):
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with urllib.request.urlopen(url, timeout=300) as resp, open(out, "wb") as fh:
        fh.write(resp.read())


def refuse_overwrite(out, force):
    if os.path.exists(out) and not force:
        sys.exit(f"{out} exists: move it to backup/ first or pass --force")


def describe(kind, body):
    """Dry-run summary: no data URLs, no key."""
    def strip(v):
        if isinstance(v, str) and v.startswith("data:"):
            return f"<{v.split(';', 1)[0][5:]} {len(v)} chars>"
        if isinstance(v, dict):
            return {k: strip(x) for k, x in v.items()}
        if isinstance(v, list):
            return [strip(x) for x in v]
        return v
    print(f"[dry-run] {kind}")
    print(json.dumps(strip(body), ensure_ascii=False, indent=2))


def cmd_image(a, client):
    refs = [{"image": data_url(p)} for p in a.refs]
    body = {"model": a.model,
            "input": {"messages": [{"role": "user", "content": refs + [{"text": read_text(a.prompt)}]}]},
            "parameters": {"size": a.size, "prompt_extend": True, "watermark": False, "n": 1,
                           "negative_prompt": read_text(a.neg_file) if a.neg_file else IMAGE_NEG}}
    if a.dry_run:
        return describe("image (about 0.04 USD)", body)
    refuse_overwrite(a.out, a.force)
    j = client.call("/services/aigc/multimodal-generation/generation", body)
    items = j.get("output", {}).get("choices", [{}])[0].get("message", {}).get("content", [])
    urls = [c.get("image") for c in items if c.get("image")]
    if not urls:
        sys.exit("no image in response")
    download(urls[0], a.out)
    print("ok", a.out)


def cmd_i2v(a, client):
    body = {"model": a.model,
            "input": {"prompt": read_text(a.prompt),
                      "negative_prompt": read_text(a.neg_file) if a.neg_file else VIDEO_NEG,
                      "media": [{"type": "first_frame", "url": data_url(a.frame)}]},
            "parameters": {"resolution": a.resolution, "duration": int(a.duration),
                           "prompt_extend": True, "watermark": False}}
    if a.dry_run:
        return describe(f"i2v {a.duration}s (about {0.10 * int(a.duration):.2f} USD at 720P)", body)
    refuse_overwrite(a.out, a.force)
    j = client.call("/services/aigc/video-generation/video-synthesis", body, {"X-DashScope-Async": "enable"})
    task_id = j.get("output", {}).get("task_id") or sys.exit("no task id")
    print("task submitted", flush=True)
    out, secs = client.poll(task_id, 15, 1500)
    download(out["video_url"], a.out)
    print("ok", a.out, f"{secs:.0f}s")


def cmd_edit(a, client):
    inp = {"prompt": read_text(a.prompt), "images": [data_url(a.base)]}
    if a.function:  # older wanx-imageedit style
        inp = {"function": a.function, "prompt": read_text(a.prompt), "base_image_url": data_url(a.base)}
        if a.mask:
            inp["mask_image_url"] = data_url(a.mask)
    body = {"model": a.model, "input": inp, "parameters": {"n": 1}}
    if a.dry_run:
        return describe("edit (about 0.03-0.04 USD)", body)
    refuse_overwrite(a.out, a.force)
    j = client.call("/services/aigc/image2image/image-synthesis", body, {"X-DashScope-Async": "enable"})
    task_id = j.get("output", {}).get("task_id") or sys.exit("no task id")
    print("task submitted", flush=True)
    out, secs = client.poll(task_id, 5, 900)
    urls = [r.get("url") for r in (out.get("results") or []) if r.get("url")]
    if out.get("output_image_url"):
        urls.append(out["output_image_url"])
    if not urls:
        sys.exit("no result url")
    download(urls[0], a.out)
    print("ok", a.out, f"{secs:.0f}s")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--env-file", action="append", default=[],
                   help="env file holding DASHSCOPE_API_KEY or QWEN_API_KEY (repeatable)")
    p.add_argument("--api-base", dest="api_base", default=os.environ.get("DASHSCOPE_BASE_URL", DEFAULT_BASE),
                   help="DashScope endpoint (https://dashscope*.aliyuncs.com/...). The API key is sent here")
    p.add_argument("--dry-run", action="store_true", help="print the request without images or key; no charge")
    p.add_argument("--force", action="store_true", help="overwrite an existing output")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("image", help="still from reference photos (qwen-image-2.0)")
    s.add_argument("--prompt", required=True)
    s.add_argument("--size", required=True, help="1664*928 (16:9), 928*1664 (9:16), 1328*1328")
    s.add_argument("--out", required=True)
    s.add_argument("--neg-file")
    s.add_argument("--model", default="qwen-image-2.0")
    s.add_argument("refs", nargs="+", help="reference images: cropped photo first, then face reference")

    s = sub.add_parser("i2v", help="clip from a first frame (wan2.7-i2v)")
    s.add_argument("--prompt", required=True)
    s.add_argument("--frame", required=True)
    s.add_argument("--duration", required=True, type=int)
    s.add_argument("--out", required=True)
    s.add_argument("--neg-file")
    s.add_argument("--resolution", default="720P")
    s.add_argument("--model", default="wan2.7-i2v")

    s = sub.add_parser("edit", help="text-instructed image edit (wan2.5-i2i-preview)")
    s.add_argument("--prompt", required=True)
    s.add_argument("--base", required=True, help="image with the area to replace painted flat grey")
    s.add_argument("--out", required=True)
    s.add_argument("--model", default="wan2.5-i2i-preview")
    s.add_argument("--function", help="only for wanx-imageedit style models (e.g. expand)")
    s.add_argument("--mask")

    a = p.parse_args()
    env_files = a.env_file + [f for f in os.environ.get("DASHSCOPE_ENV_FILES", "").split(":") if f]
    client = Client(check_api_base(a.api_base), env_files)
    {"image": cmd_image, "i2v": cmd_i2v, "edit": cmd_edit}[a.cmd](a, client)


if __name__ == "__main__":
    main()
