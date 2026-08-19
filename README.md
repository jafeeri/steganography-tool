# 🕵️ Steganography Tool

**Hide a secret message or file inside a PNG image or WAV audio clip — then extract it back.** Optionally encrypt the payload with a password first, so even if someone *finds* it, they can't read it.

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)
![Tests](https://img.shields.io/badge/tests-regression%20%2B%20fuzz-brightgreen)
![Carriers](https://img.shields.io/badge/carriers-PNG%20%7C%20WAV-orange)

> **Steganography hides that a message *exists*. Cryptography hides what it *says*.** This tool does the first, and can layer on the second. See [ethics & scope](#-ethics--scope).

---

## See it work

The stego image is **pixel-identical to the eye** — yet the payload is physically there. The third panel maps exactly which pixels changed:

![LSB steganography demo: cover, stego, and changed-pixel map](examples/lsb_demo.png)

*(Panels 1 & 2 look the same because each hidden bit changes a colour value by at most 1. Panel 3 lights up where the ~6 KB message lives — the top band of the image. Regenerate it with `python examples/make_demo.py`.)*

### Try the included real example
`examples/demo1.png` is a plain cover image. `examples/Encrypted.png` is that **same image with a password-encrypted message hidden inside** — open both, they're indistinguishable. Hiding a short encrypted message changed just **114 of 581,160 pixels (0.02%)**. Reveal it with your own password:

```bash
python cli.py reveal examples/Encrypted.png -p
```

---

## Why this exists (the pain)

Encryption scrambles your message into obvious gibberish — which *announces* "a secret is here." In a monitored channel (censorship, a border search, workplace DLP), **being caught carrying a secret is itself the danger**, not the contents. Steganography solves the other half: it hides the message inside an ordinary-looking file nobody inspects. Combine both — **encrypt, then hide** — and an observer sees a plain photo; even if they dig out the payload, they hit unreadable ciphertext.

## What it does

- **Hide** a message or any file inside a **PNG** or **WAV** carrier.
- **Reveal** it back, byte-for-byte.
- **Capacity** check — how much a given carrier can hold.
- Optional **password** → the payload is encrypted with **AES-256-GCM** (key from **scrypt**) *before* being hidden.
- **Tiny GUI** (tkinter) **and** a scriptable **CLI**.

## Install

```bash
git clone https://github.com/jafeeri/steganography-tool.git
cd steganography-tool
pip install -r requirements.txt
```
Dependencies: [Pillow](https://python-pillow.org/) (images) and [cryptography](https://cryptography.io/) (AES-GCM + scrypt). Everything else is the Python standard library.

## Usage

### GUI
```bash
python gui.py
```
Pick a `.png`/`.wav` carrier, type a message (or attach a file), optionally set a password, and hit **Hide → save**. **Reveal** pulls a payload back out.

### CLI
```bash
# how much can this carrier hold?
python cli.py capacity photo.png

# hide a message (‑p with no value prompts for the password, keeping it out of shell history)
python cli.py hide photo.png -m "meet at the docks, 0300" -o secret.png -p

# reveal it
python cli.py reveal secret.png -p

# hide a whole file inside audio
python cli.py hide song.wav -f passport.pdf -o song_out.wav
python cli.py reveal song_out.wav -o recovered.pdf
```

Failures are clean, never a stack trace:
```text
$ python cli.py reveal ordinary.png
error: no hidden payload found (magic mismatch)

$ python cli.py reveal secret.png -p wrongpass
error: wrong password, or the carrier was altered/corrupted
```

## How it works

```
        ┌── password given? ──┐
        │         yes          │  no
        ▼                      ▼
  AES-256-GCM encrypt     (payload as-is)
  (scrypt-derived key)         │
        └──────────┬───────────┘
                   ▼
      prepend a 9-byte HEADER            "STG1" + flags + length
                   ▼
      LSB-embed header + payload  ──▶  new PNG / WAV (looks identical)

  reveal = run it all backwards, stopping exactly where the header's
           length field says the payload ends.
```

- **LSB (least-significant bit):** every colour channel / audio sample is a byte (0–255). Flipping its *last* bit changes the value by only 1 — invisible / inaudible. We store one payload bit per carrier byte, so **8 carrier bytes hold 1 payload byte** (a 200×200 RGB photo ≈ 14.6 KB of capacity).
- **The header** carries a magic marker (`STG1`, so revealing a clean file fails cleanly) and the payload length (so the decoder knows exactly when to stop).
- **The encryption layer** uses AES-256-GCM — *authenticated*, so a wrong password fails loudly instead of returning plausible garbage — with the key stretched from your password by scrypt (salted, memory-hard). We use the vetted `cryptography` library rather than hand-rolling a cipher.

### ⚠️ Lossless carriers only — PNG, not JPEG
LSB data lives in the tiniest detail of each byte. **PNG** and **uncompressed WAV** are *lossless* — every byte is preserved, so the payload survives. **JPEG** and **MP3** are *lossy*: they compress by throwing away exactly that low-order detail, which **destroys the hidden payload**. So don't re-save a stego image as JPEG, screenshot it, or send it through a chat app that recompresses images.

## Testing

```bash
python test_stego.py
```
A framework-free regression suite: happy-path round-trips, edge inputs (empty, all byte values, unicode, exact-capacity boundary), carrier variety (grayscale/RGBA/palette PNG; 8/16/24-bit mono+stereo WAV), failure paths (wrong password, no payload, overflow, corruption), **plus a 300-iteration fuzz loop** of random payloads/passwords. CI runs it on Python 3.10–3.12 (`.github/workflows/ci.yml`).

## Project layout

```
stego/
  core.py     # carrier-agnostic LSB pack/unpack + 9-byte header
  image.py    # PNG carrier (Pillow)
  audio.py    # WAV carrier (stdlib wave, low byte per sample)
  crypto.py   # AES-256-GCM + scrypt
  __init__.py # public API: hide() / reveal() / capacity()
cli.py        # command-line front-end
gui.py        # tkinter front-end
test_stego.py # regression + fuzz suite
examples/     # the demo figure + its generator
```

## 🔒 Ethics & scope

This is an **educational tool** built to teach LSB steganography.

- **Hiding is not encryption.** By default the payload is only *hidden*, not *protected* — if someone finds it, they can read it. Use the password option to encrypt it.
- **It's detectable by design.** Naive LSB embedding is caught by standard statistical *steganalysis* (chi-square, RS analysis). This tool does **not** try to evade detection — that's a deliberate non-goal. It hides from a casual observer, not a forensics lab.
- Use it on your own data, for learning, and lawfully.

## License

[MIT](LICENSE) © Ali Mehdi Jaffery ([@jafeeri](https://github.com/jafeeri))
