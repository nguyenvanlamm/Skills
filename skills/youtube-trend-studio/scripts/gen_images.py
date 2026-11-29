#!/usr/bin/env python3
"""Scene images from Cloudflare Workers AI (FLUX.2 klein; free within 10,000 neurons a day).

Standard library plus Pillow; needs no other project.

    gen_images.py videos/<slug>/image_prompts.json videos/<slug>/assets/ai [--vertical]

image_prompts.json is {"<name>": "<English prompt>"}. Existing images are skipped, so a
re-run only fills gaps. Every image gets the channel's "Ảnh minh hoạ AI" tag; the
untagged original is kept in <out>/raw/.

Credentials: $CLOUDFLARE_API_TOKEN and $CLOUDFLARE_ACCOUNT_ID, or the same two lines
(KEY=value) in ~/.config/youtube-trend-studio/cloudflare.env.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dtg_common as C  # noqa: E402

API = "https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{model}"
MODEL = "@cf/black-forest-labs/flux-2-klein-4b"
ENV_FILE = Path.home() / ".config" / "youtube-trend-studio" / "cloudflare.env"
STYLE = ", photorealistic documentary photograph, natural light, sharp focus"
AVOID = ("text, letters, words, captions, watermark, logo, signage, license plate, cartoon, illustration, "
         "extra fingers, distorted hands")
LABEL = "Ảnh minh hoạ AI"


class Quota(Exception):
    pass


def credentials() -> tuple[str, str]:
    env = dict(os.environ)
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env.setdefault(k.strip(), v.strip().strip("\"'"))
    token, account = env.get("CLOUDFLARE_API_TOKEN", ""), env.get("CLOUDFLARE_ACCOUNT_ID", "")
    if not token or not account:
        sys.exit("Missing Cloudflare credentials. Set CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID, "
                 f"or write them as KEY=value lines in {ENV_FILE} (see references/setup.md, section 7).")
    return token, account


def multipart(fields: dict[str, str]) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    body = b"".join(
        f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode("utf-8") for k, v in fields.items()
    ) + f"--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"


def generate(token: str, account: str, prompt: str, width: int, height: int, seed: int) -> Image.Image:
    body, ctype = multipart({"prompt": f"{prompt}{STYLE}. Avoid: {AVOID}", "width": str(width),
                             "height": str(height), "seed": str(seed)})
    req = urllib.request.Request(API.format(account=account, model=MODEL), data=body, method="POST",
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            payload = json.load(resp)
    except urllib.error.HTTPError as err:
        text = err.read().decode("utf-8", "replace")[:400]
        low = text.lower()
        if err.code in (401, 403):
            sys.exit(f"Cloudflare rejected the token ({err.code}). It needs the Workers AI permission. {text}")
        if "4006" in text or "neuron" in low or "allocation" in low:
            raise Quota("Today's 10,000 free neurons are used up; the allowance resets at 00:00 UTC (07:00 in Vietnam).")
        raise RuntimeError(f"Cloudflare error {err.code}: {text}")
    except urllib.error.URLError as err:
        raise RuntimeError(f"network error: {err.reason}")
    b64 = (payload.get("result") or payload).get("image")
    if not b64:
        raise RuntimeError(f"no image in the response: {str(payload)[:300]}")
    if b64.startswith("data:"):
        b64 = b64.split(",", 1)[1]
    img = Image.open(io.BytesIO(base64.b64decode(b64)))
    img.load()
    return img.convert("RGB")


def tag(img: Image.Image, font_path: Path | None) -> Image.Image:
    img = img.convert("RGB")
    d = ImageDraw.Draw(img, "RGBA")
    size = max(18, img.width // 70)
    f = ImageFont.truetype(str(font_path), size) if font_path and font_path.exists() else ImageFont.load_default(size)
    w = d.textlength(LABEL, font=f)
    x, y = img.width - w - 28, 22
    d.rounded_rectangle([x - 12, y - 6, x + w + 12, y + size + 10], radius=8, fill=(0, 0, 0, 140))
    d.text((x, y), LABEL, font=f, fill=(255, 255, 255, 230))
    return img


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("prompts", help='JSON file: {"name": "prompt in English"}')
    ap.add_argument("out_dir")
    ap.add_argument("--vertical", action="store_true", help="1008x1792 for Shorts instead of 1792x1008")
    ap.add_argument("--seed", type=int, default=1000)
    ap.add_argument("--project")
    a = ap.parse_args()
    prompts = json.loads(Path(a.prompts).read_text(encoding="utf-8"))
    out = Path(a.out_dir)
    (out / "raw").mkdir(parents=True, exist_ok=True)
    try:
        font = C.find_project(Path(a.project) if a.project else out) / "assets/fonts/BeVietnamPro-SemiBold.ttf"
    except SystemExit:
        font = None
    token, account = credentials()
    w, h = (1008, 1792) if a.vertical else (1792, 1008)
    done = failed = 0
    for i, (name, prompt) in enumerate(prompts.items()):
        dest = out / f"{name}.png"
        if dest.exists():
            continue
        for attempt in range(3):
            try:
                img = generate(token, account, prompt, w, h, a.seed + i + attempt * 97)
            except Quota as q:
                print(json.dumps({"done": done, "failed": failed, "stopped": str(q)}, ensure_ascii=False))
                return
            except RuntimeError as err:
                print(f"[img] {name}: {err}", flush=True)
                time.sleep(5)
                continue
            img.save(out / "raw" / f"{name}.png")
            tag(img, font).save(dest)
            done += 1
            print(f"[img] {name}", flush=True)
            break
        else:
            failed += 1
    print(json.dumps({"done": done, "failed": failed, "skipped": len(prompts) - done - failed}))


if __name__ == "__main__":
    main()
