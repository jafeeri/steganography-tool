"""PNG carrier: hide bytes in the LSB of every RGB(A) channel.

PNG is lossless (DEFLATE), so every LSB we set is preserved on disk. We always
convert to a deterministic mode (RGB/RGBA) so encode and decode see the same
byte layout, and we always save as PNG. Saving to a lossy format (JPEG) would
round the pixels and destroy the payload -- that is why output is PNG-only.
"""
from PIL import Image
from . import core


def _pixels(path):
    img = Image.open(path)
    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGB")
    return img, bytearray(img.tobytes())


def encode(in_path, out_path, payload: bytes, flags: int = 0):
    img, data = _pixels(in_path)
    core.embed(data, payload, flags)
    Image.frombytes(img.mode, img.size, bytes(data)).save(out_path, "PNG")


def decode(in_path):
    _, data = _pixels(in_path)
    return core.extract(data)


def capacity(in_path) -> int:
    _, data = _pixels(in_path)
    return core.capacity(len(data))
