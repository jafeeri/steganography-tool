"""Optional AES-GCM encryption of the payload before it is hidden.

Steganography hides that a message *exists*; it does not protect the contents.
If someone finds the payload they can read it. Encrypting first closes that gap.
Password -> scrypt (salted KDF) -> 256-bit key -> AES-GCM (authenticated). GCM
means a wrong password fails loudly (InvalidTag) instead of returning garbage.

We use the `cryptography` library rather than hand-rolling a cipher: rolling
your own crypto is the classic way to ship a broken security tool.
"""
import os
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

_SALT = 16
_NONCE = 12
_N, _R, _P = 2 ** 14, 8, 1  # scrypt cost params (interactive-login strength)


def _key(password: str, salt: bytes) -> bytes:
    return Scrypt(salt=salt, length=32, n=_N, r=_R, p=_P).derive(password.encode())


def encrypt(plaintext: bytes, password: str) -> bytes:
    salt, nonce = os.urandom(_SALT), os.urandom(_NONCE)
    ct = AESGCM(_key(password, salt)).encrypt(nonce, plaintext, None)
    return salt + nonce + ct


def decrypt(blob: bytes, password: str) -> bytes:
    salt, nonce, ct = blob[:_SALT], blob[_SALT:_SALT + _NONCE], blob[_SALT + _NONCE:]
    try:
        return AESGCM(_key(password, salt)).decrypt(nonce, ct, None)
    except InvalidTag:
        # GCM auth failed: wrong password, or the carrier was altered/truncated.
        # Translate the (message-less) crypto exception into a clear one so both
        # CLI and GUI show something useful instead of a blank/scary error.
        raise ValueError("wrong password, or the carrier was altered/corrupted") from None
