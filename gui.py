"""Tiny tkinter GUI. Load a PNG/WAV carrier, hide a message or file, reveal it back.

stdlib only (tkinter) on top of the `stego` package. Run: python gui.py
"""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import stego


class App:
    def __init__(self, root):
        root.title("Steganography Tool")
        self.carrier = tk.StringVar()
        self.attach = tk.StringVar()
        self.password = tk.StringVar()

        pad = dict(padx=6, pady=4, sticky="we")
        f = ttk.Frame(root, padding=10)
        f.grid(sticky="nwes")
        f.columnconfigure(1, weight=1)

        ttk.Label(f, text="Carrier (.png/.wav)").grid(row=0, column=0, **pad)
        ttk.Entry(f, textvariable=self.carrier).grid(row=0, column=1, **pad)
        ttk.Button(f, text="Browse", command=self._pick_carrier).grid(row=0, column=2, **pad)

        ttk.Label(f, text="Secret message").grid(row=1, column=0, **pad)
        self.msg = tk.Text(f, height=5, width=40)
        self.msg.grid(row=1, column=1, columnspan=2, **pad)

        ttk.Label(f, text="…or attach file").grid(row=2, column=0, **pad)
        ttk.Entry(f, textvariable=self.attach).grid(row=2, column=1, **pad)
        ttk.Button(f, text="Browse", command=self._pick_attach).grid(row=2, column=2, **pad)

        ttk.Label(f, text="Password (optional)").grid(row=3, column=0, **pad)
        ttk.Entry(f, textvariable=self.password, show="•").grid(row=3, column=1, columnspan=2, **pad)

        bar = ttk.Frame(f)
        bar.grid(row=4, column=0, columnspan=3, pady=8)
        ttk.Button(bar, text="Hide → save", command=self.hide).grid(row=0, column=0, padx=6)
        ttk.Button(bar, text="Reveal", command=self.reveal).grid(row=0, column=1, padx=6)
        ttk.Button(bar, text="Capacity", command=self.capacity).grid(row=0, column=2, padx=6)

        self.status = ttk.Label(f, text="Ready.", foreground="#555")
        self.status.grid(row=5, column=0, columnspan=3, sticky="w", padx=6)

    def _pw(self):
        return self.password.get() or None

    def _pick_carrier(self):
        p = filedialog.askopenfilename(filetypes=[("Carriers", "*.png *.wav")])
        if p:
            self.carrier.set(p)

    def _pick_attach(self):
        p = filedialog.askopenfilename()
        if p:
            self.attach.set(p)

    def _say(self, text, error=False):
        self.status.config(text=text, foreground="#b00" if error else "#070")

    def hide(self):
        try:
            carrier = self.carrier.get()
            if self.attach.get():
                payload = open(self.attach.get(), "rb").read()
            else:
                payload = self.msg.get("1.0", "end-1c").encode()
            if not payload:
                raise ValueError("nothing to hide: type a message or attach a file")
            ext = ".png" if carrier.lower().endswith(".png") else ".wav"
            out = filedialog.asksaveasfilename(defaultextension=ext,
                                               filetypes=[("Carrier", "*" + ext)])
            if not out:
                return
            stego.hide(carrier, out, payload, self._pw())
            self._say(f"Hid {len(payload)} bytes in {out}")
        except Exception as e:
            self._say(str(e), error=True)

    def reveal(self):
        try:
            data = stego.reveal(self.carrier.get(), self._pw())
            try:
                text = data.decode()
            except UnicodeDecodeError:
                out = filedialog.asksaveasfilename(title="Save recovered file")
                if out:
                    open(out, "wb").write(data)
                    self._say(f"Recovered {len(data)} binary bytes -> {out}")
                return
            self.msg.delete("1.0", "end")
            self.msg.insert("1.0", text)
            self._say(f"Revealed {len(data)} bytes.")
        except Exception as e:
            self._say(str(e), error=True)

    def capacity(self):
        try:
            n = stego.capacity(self.carrier.get())
            self._say(f"Capacity: {n} bytes (~{n // 1024} KiB).")
        except Exception as e:
            self._say(str(e), error=True)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
