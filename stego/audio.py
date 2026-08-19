"""WAV carrier: hide bytes in the LSB of each PCM sample's low byte.

Uncompressed PCM only (the stdlib `wave` module refuses anything else) -- this
is the audio analogue of "PNG not JPEG". PCM samples are little-endian, so the
low byte sits at offset 0 of each sample; we touch only that byte. Touching the
high byte's LSB would shift a 16-bit sample by 256 and be audible, so we skip it.
"""
import wave
from . import core


def _read(path):
    with wave.open(str(path), "rb") as w:
        params = w.getparams()
        frames = bytearray(w.readframes(w.getnframes()))
    return params, frames


def encode(in_path, out_path, payload: bytes, flags: int = 0):
    params, frames = _read(in_path)
    sw = params.sampwidth
    low = bytearray(frames[::sw])  # low byte of every sample
    core.embed(low, payload, flags)
    frames[::sw] = low
    with wave.open(str(out_path), "wb") as w:
        w.setparams(params)
        w.writeframes(bytes(frames))


def decode(in_path):
    params, frames = _read(in_path)
    return core.extract(frames[:: params.sampwidth])


def capacity(in_path) -> int:
    params, frames = _read(in_path)
    return core.capacity(len(frames[:: params.sampwidth]))
