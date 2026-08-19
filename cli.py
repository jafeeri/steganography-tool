"""Command-line front-end. Scriptable twin of the GUI.

    python cli.py hide   carrier.png -m "secret"        -o out.png [-p pass]
    python cli.py hide   carrier.wav -f secret.pdf       -o out.wav [-p pass]
    python cli.py reveal out.png [-p pass] [-o recovered.bin]
    python cli.py capacity carrier.png
"""
import argparse
import sys
from getpass import getpass

import stego


def _password(arg):
    # -p with no value -> prompt (keeps the secret out of shell history)
    return getpass("password: ") if arg == "" else arg


def cmd_hide(a):
    payload = open(a.file, "rb").read() if a.file else a.message.encode()
    stego.hide(a.carrier, a.out, payload, _password(a.password) if a.password is not None else None)
    print(f"hidden {len(payload)} bytes -> {a.out}")


def cmd_reveal(a):
    data = stego.reveal(a.carrier, _password(a.password) if a.password is not None else None)
    if a.out:
        open(a.out, "wb").write(data)
        print(f"recovered {len(data)} bytes -> {a.out}")
        return
    try:
        print(data.decode())
    except UnicodeDecodeError:
        sys.stderr.write("payload is binary; re-run with -o FILE to save it\n")
        sys.exit(2)


def cmd_capacity(a):
    n = stego.capacity(a.carrier)
    print(f"{n} bytes (~{n // 1024} KiB) available in {a.carrier}")


def main(argv=None):
    p = argparse.ArgumentParser(description="LSB steganography for PNG/WAV.")
    sub = p.add_subparsers(dest="cmd", required=True)

    h = sub.add_parser("hide", help="hide a message or file in a carrier")
    h.add_argument("carrier")
    g = h.add_mutually_exclusive_group(required=True)
    g.add_argument("-m", "--message")
    g.add_argument("-f", "--file")
    h.add_argument("-o", "--out", required=True)
    h.add_argument("-p", "--password", nargs="?", const="", default=None)
    h.set_defaults(func=cmd_hide)

    r = sub.add_parser("reveal", help="extract a hidden payload")
    r.add_argument("carrier")
    r.add_argument("-o", "--out")
    r.add_argument("-p", "--password", nargs="?", const="", default=None)
    r.set_defaults(func=cmd_reveal)

    c = sub.add_parser("capacity", help="how many payload bytes fit")
    c.add_argument("carrier")
    c.set_defaults(func=cmd_capacity)

    a = p.parse_args(argv)
    try:
        a.func(a)
    except Exception as e:  # user-facing tool: clean message, never a raw traceback
        sys.stderr.write(f"error: {e}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
