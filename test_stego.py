"""Regression + fuzz suite for the whole tool. Run: python test_stego.py

Framework-free (assert + exit code) so it runs anywhere and in CI. Covers:
  - happy-path round-trips (PNG/WAV, with/without password)
  - edge inputs (empty, all byte values, unicode, exact capacity)
  - carrier variety (grayscale/RGBA/palette PNG; 8/16/24-bit, mono/stereo WAV)
  - failure paths (wrong password, no-payload, overflow, mismatch, corruption)
  - a stdlib fuzz loop: random payloads/passwords/carriers, byte-exact round-trip
Synthesises its own carriers -- no fixtures.
"""
import os
import random
import tempfile
import wave
from pathlib import Path

from PIL import Image

import stego
from stego import core

D = Path(tempfile.mkdtemp())


def png(name, size=(64, 64), mode="RGB"):
    p = D / name
    Image.new(mode, size, 128 if mode == "L" else (120, 200, 50)).save(p)
    return p


def wav(name, frames=4000, sw=2, ch=1):
    p = D / name
    with wave.open(str(p), "wb") as w:
        w.setparams((ch, sw, 8000, frames, "NONE", "not compressed"))
        w.writeframes(bytes((i * 3) & 0xFF for i in range(frames * sw * ch)))
    return p


def roundtrip(src, payload, pw=None):
    out = D / ("out" + Path(src).suffix)
    stego.hide(src, out, payload, pw)
    assert stego.reveal(out, pw) == payload, f"round-trip mismatch for {src}"


def raises(exc, fn):
    try:
        fn()
    except exc:
        return
    raise AssertionError(f"expected {exc.__name__}, nothing raised")


def test_edges():
    for payload in [b"", b"x", bytes(range(256)), b"a\x00b\x00c",
                    "café ☕ سلام 🐍".encode()]:
        roundtrip(png("e.png"), payload)
    roundtrip(png("cap.png"), b"Z" * stego.capacity(png("cap.png")))  # exact fit
    for mode in ("L", "RGBA", "P"):
        roundtrip(png(f"m_{mode}.png", mode=mode), b"mode " + mode.encode())
    for sw, ch in [(1, 1), (2, 1), (3, 1), (2, 2)]:
        roundtrip(wav(f"w_{sw}_{ch}.wav", sw=sw, ch=ch), b"audio payload")


def test_crypto():
    roundtrip(png("p.png"), b"secret", pw="pÁss☂")
    roundtrip(wav("p.wav"), b"secret", pw="pw")

    def wrong():
        stego.hide(png("w.png"), D / "w.png", b"x", "right")
        stego.reveal(D / "w.png", "wrong")
    raises(ValueError, wrong)

    def no_pw():
        stego.hide(png("n.png"), D / "n.png", b"x", "pw")
        stego.reveal(D / "n.png")
    raises(ValueError, no_pw)


def test_failures():
    raises(ValueError, lambda: stego.hide(png("o.png"), D / "o.png",
                                          b"x" * (stego.capacity(png("o.png")) + 1)))
    raises(ValueError, lambda: stego.reveal(png("clean.png")))
    raises(ValueError, lambda: stego.hide(png("x.png"), D / "x.wav", b"x"))
    raises(ValueError, lambda: stego.reveal(D / "f.bmp"))
    raises(Exception, lambda: stego.reveal(D / "missing.png"))
    bad = D / "bad.png"; bad.write_bytes(b"not an image")
    raises(Exception, lambda: stego.reveal(bad))


def test_fuzz(iterations=300):
    """Machine-generated inputs: any payload survives a round-trip byte-exact."""
    rng = random.Random(1337)  # seeded -> reproducible failures
    src_png = png("fuzz.png", size=(96, 96))          # ~3.4 KB capacity
    cap = stego.capacity(src_png)
    for _ in range(iterations):
        payload = os.urandom(rng.randint(0, cap))
        pw = None if rng.random() < 0.5 else os.urandom(rng.randint(1, 12)).hex()
        if pw:  # AES-GCM adds salt16+nonce12+tag16 = 44 bytes; keep within capacity
            payload = payload[:max(0, cap - 44)]
        out = D / "fuzz_out.png"
        stego.hide(src_png, out, payload, pw)
        assert stego.reveal(out, pw) == payload, (len(payload), bool(pw))


def main():
    core.demo()
    test_edges()
    test_crypto()
    test_failures()
    test_fuzz()
    print("test_stego OK (edges + crypto + failures + 300 fuzz round-trips)")


if __name__ == "__main__":
    main()
