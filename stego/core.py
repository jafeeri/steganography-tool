"""Carrier-agnostic LSB steganography.

Packs `header + payload` into the least-significant bit of each byte in a
mutable byte array (image channels or audio samples). The header is a fixed
9-byte record so the decoder knows exactly how many bits to read and can tell
a clean carrier from one that hides something.
"""
import struct

MAGIC = b"STG1"
HEADER = struct.Struct(">4sBI")  # magic(4) + flags(1) + payload length(4), big-endian
FLAG_ENCRYPTED = 0x01


def capacity(carrier_len: int) -> int:
    """Max payload bytes that fit after the fixed header (0 if there isn't even room for it)."""
    return max(0, carrier_len // 8 - HEADER.size)


def _bits(data: bytes):
    for byte in data:
        for shift in range(7, -1, -1):
            yield (byte >> shift) & 1


def _pack_bits(byte_seq) -> bytes:
    """Collapse a sequence of carrier bytes back into bytes, one LSB each (MSB-first)."""
    out, acc, n = bytearray(), 0, 0
    for byte in byte_seq:
        acc = (acc << 1) | (byte & 1)
        n += 1
        if n == 8:
            out.append(acc)
            acc, n = 0, 0
    return bytes(out)


def embed(carrier: bytearray, payload: bytes, flags: int = 0) -> bytearray:
    """Write header+payload into carrier's LSBs, in place. Raises ValueError if too large."""
    blob = HEADER.pack(MAGIC, flags, len(payload)) + payload
    if len(blob) * 8 > len(carrier):
        raise ValueError(
            f"payload too large: needs {len(blob)} bytes of capacity, "
            f"carrier holds {len(carrier) // 8}"
        )
    for i, bit in enumerate(_bits(blob)):
        carrier[i] = (carrier[i] & 0xFE) | bit
    return carrier


def extract(carrier) -> tuple[bytes, int]:
    """Read header+payload back out. Returns (payload, flags). Raises if no valid header."""
    header_bits = HEADER.size * 8
    if len(carrier) < header_bits:
        raise ValueError("carrier too small to contain a header")
    magic, flags, length = HEADER.unpack(_pack_bits(carrier[:header_bits]))
    if magic != MAGIC:
        raise ValueError("no hidden payload found (magic mismatch)")
    total_bits = (HEADER.size + length) * 8
    if total_bits > len(carrier):
        raise ValueError("declared payload length exceeds carrier capacity")
    return _pack_bits(carrier[header_bits:total_bits]), flags


def demo():
    """Self-check: round-trip through a synthetic carrier and boundary conditions."""
    carrier = bytearray(range(256)) * 40  # 10240 bytes -> 1271 usable payload bytes
    msg = b"the eagle lands at midnight"
    got, flags = extract(embed(bytearray(carrier), msg, FLAG_ENCRYPTED))
    assert got == msg, got
    assert flags == FLAG_ENCRYPTED
    # clean carrier has no magic
    try:
        extract(bytearray(carrier))
    except ValueError:
        pass
    else:
        raise AssertionError("clean carrier should not decode")
    # overflow raises
    try:
        embed(bytearray(16), b"way too much data for sixteen bytes")
    except ValueError:
        pass
    else:
        raise AssertionError("overflow should raise")
    print("core.demo OK")


if __name__ == "__main__":
    demo()
