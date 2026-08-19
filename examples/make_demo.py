"""Generate examples/lsb_demo.png -- the README's teaching figure.

Three panels: the cover image, the stego image (visually identical), and a map
of which pixels actually changed (amplified). The changed-pixel map lights up
exactly where the payload lives -- proving the hide is invisible to the eye yet
physically present. Run from the repo root:  python examples/make_demo.py
"""
import os
import random
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw, ImageFont
import stego

W, H = 384, 384
random.seed(7)

# A natural-ish cover: smooth gradient + fine noise, so its LSB plane is noisy
# (like a real photo) rather than flat.
cover = Image.new("RGB", (W, H))
px = cover.load()
for y in range(H):
    for x in range(W):
        r = (x * 255) // W
        g = (y * 255) // H
        b = 128 + random.randint(-40, 40)
        n = random.randint(-6, 6)
        px[x, y] = (max(0, min(255, r + n)), max(0, min(255, g + n)),
                    max(0, min(255, b + n)))
cover.save("examples/cover.png")

# Hide a chunky payload (unencrypted, so its footprint is easy to see).
payload = ("This message is hidden in the least-significant bits of the pixels "
           "above. You cannot see it, but the right panel shows exactly which "
           "pixels changed. ") * 40
stego.hide("examples/cover.png", "examples/stego.png", payload.encode())
shown = stego.reveal("examples/stego.png").decode()
assert shown.startswith("This message is hidden")

# Build the "changed pixels" map.
stego_img = Image.open("examples/stego.png")
cov, ste = cover.load(), stego_img.load()
diff = Image.new("L", (W, H))
dpx = diff.load()
for y in range(H):
    for x in range(W):
        changed = any(cov[x, y][c] != ste[x, y][c] for c in range(3))
        dpx[x, y] = 255 if changed else 0

# Compose the 3-panel figure with labels.
gap, label_h = 12, 26
panel = Image.new("RGB", (W * 3 + gap * 2, H + label_h), (250, 250, 250))
panel.paste(cover, (0, label_h))
panel.paste(stego_img, (W + gap, label_h))
panel.paste(diff.convert("RGB"), (W * 2 + gap * 2, label_h))
d = ImageDraw.Draw(panel)
try:
    font = ImageFont.truetype("arial.ttf", 15)
except OSError:
    font = ImageFont.load_default()
for i, text in enumerate(["1. Cover (original)", "2. Stego (looks identical)",
                          "3. Changed pixels = payload"]):
    d.text((i * (W + gap) + 4, 5), text, fill=(20, 20, 20), font=font)
panel.save("examples/lsb_demo.png")
print(f"wrote examples/lsb_demo.png  (hid {len(payload)} bytes)")
