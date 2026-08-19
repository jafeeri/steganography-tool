"""LSB steganography for PNG images and WAV audio, with optional AES-GCM encryption.

Pipeline:  password? -> AES-GCM -> ciphertext -> LSB-hide -> carrier
Reverse:   carrier -> LSB-extract -> ciphertext -> AES-GCM -> plaintext
"""
from . import core, crypto, image, audio

__all__ = ["hide", "reveal", "capacity", "core", "crypto", "image", "audio"]


def _carrier(path: str):
    p = str(path).lower()
    if p.endswith(".png"):
        return image
    if p.endswith(".wav"):
        return audio
    raise ValueError("carrier must be a .png or .wav file")


def hide(in_path: str, out_path: str, payload: bytes, password: str | None = None):
    """Encrypt (if password) then hide `payload` in `in_path`, writing `out_path`."""
    if _carrier(in_path) is not _carrier(out_path):
        raise ValueError("input and output must be the same carrier type")
    flags = 0
    if password:
        payload = crypto.encrypt(payload, password)
        flags |= core.FLAG_ENCRYPTED
    _carrier(in_path).encode(in_path, out_path, payload, flags)


def reveal(in_path: str, password: str | None = None) -> bytes:
    """Extract the hidden payload, decrypting if it was encrypted."""
    payload, flags = _carrier(in_path).decode(in_path)
    if flags & core.FLAG_ENCRYPTED:
        if not password:
            raise ValueError("payload is encrypted -- a password is required")
        payload = crypto.decrypt(payload, password)
    return payload


def capacity(in_path: str) -> int:
    """Max payload bytes this carrier can hold (before any encryption overhead)."""
    return _carrier(in_path).capacity(in_path)
