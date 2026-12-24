#!/usr/bin/env python3
"""Regenerates per-gym home-screen icons, manifests and QR codes from the BRANDS list in index.html.

Usage:  python3 tools/make_assets.py https://your-site/path/   [output_dir_for_qr]
Run it again whenever a gym is added to BRANDS in index.html.
Needs: pillow, opencv-python (cv2.QRCodeEncoder).
"""
import re, sys, os, json
from PIL import Image, ImageDraw, ImageFont
import cv2, numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
base = (sys.argv[1] if len(sys.argv) > 1 else "https://example.com/").rstrip("/") + "/"
qr_out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "qr")
os.makedirs(os.path.join(ROOT, "icons"), exist_ok=True)
os.makedirs(os.path.join(ROOT, "manifests"), exist_ok=True)
os.makedirs(qr_out, exist_ok=True)

html = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
block = html[html.index("const BRANDS = {"): html.index("function applyBrandTheme")]
brands = {}
for m in re.finditer(r"(\w+):\s*\{\s*label:\s*'([^']+)',\s*wordmarkPlain:\s*'([^']+)',\s*wordmarkAccent:\s*'([^']+)',\s*bg:'(#\w+)'.*?accent:'(#\w+)'", block, re.S):
    brands[m.group(1)] = dict(label=m.group(2), plain=m.group(3), accent_word=m.group(4), bg=m.group(5), accent=m.group(6))

def font(size, bold=True):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def icon(b, size):
    S = size * 4
    im = Image.new("RGB", (S, S), b["bg"])
    d = ImageDraw.Draw(im)
    text = (b["plain"][0] + b["accent_word"][0]).upper()
    f = font(int(S * 0.46))
    w = d.textlength(text, font=f)
    bbox = d.textbbox((0, 0), text, font=f)
    h = bbox[3] - bbox[1]
    d.text(((S - w) / 2 - bbox[0], (S - h) / 2 - bbox[1]), text, font=f, fill=b["accent"])
    return im.resize((size, size), Image.LANCZOS)

def qr(url):
    enc = cv2.QRCodeEncoder.create()
    code = enc.encode(url)
    code = np.where(code > 0, 255, 0).astype("uint8")
    code = cv2.copyMakeBorder(code, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255)
    scale = max(1, 900 // code.shape[0])
    code = cv2.resize(code, None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST)
    return Image.fromarray(code).convert("RGB")

for gid, b in brands.items():
    for size in (180, 192, 512):
        icon(b, size).save(os.path.join(ROOT, "icons", f"{gid}-{size}.png"))
    manifest = {
        "name": b["label"], "short_name": b["label"],
        "start_url": f"../?gym={gid}", "scope": "../",
        "display": "standalone", "orientation": "portrait",
        "background_color": b["bg"], "theme_color": b["bg"],
        "icons": [
            {"src": f"../icons/{gid}-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": f"../icons/{gid}-512.png", "sizes": "512x512", "type": "image/png"},
        ],
    }
    json.dump(manifest, open(os.path.join(ROOT, "manifests", f"{gid}.json"), "w"), indent=2)
    url = f"{base}?gym={gid}"
    q = qr(url)
    W = q.width + 120
    sheet = Image.new("RGB", (W, q.height + 330), "white")
    sheet.paste(q, (60, 150))
    d = ImageDraw.Draw(sheet)
    title = b["label"]
    f1 = font(64); f2 = font(34)
    d.text(((W - d.textlength(title, font=f1)) / 2, 40), title, font=f1, fill="black")
    sub = "Scan to open your workout app"
    d.text(((W - d.textlength(sub, font=f2)) / 2, 150 + q.height + 25), sub, font=f2, fill="black")
    sub2 = "Then follow the steps to add it to your home screen"
    f3 = font(26)
    d.text(((W - d.textlength(sub2, font=f3)) / 2, 150 + q.height + 80), sub2, font=f3, fill="#444444")
    sheet.save(os.path.join(qr_out, f"qr-{gid}.png"))
    print(gid, "->", url)
