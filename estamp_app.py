"""
e-Stamp  -  desktop prototype (Tkinter, Python 3.8 for Windows 7 and later).
Tabs: Stamp_Designer | Stamp_Doc | Sequences | Batch Sequences | Merge_Edit | Redact | OCR_Scan | About
"""
import os
import getpass
import datetime
import traceback
import platform
import webbrowser
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser, simpledialog

from PIL import Image, ImageOps, ImageTk

import estamp_engine as eng
import estamp_extra as X

APP_TITLE = "e-Stamp  (prototype)"
CAPTION = "Developed by Sayed Mahaboob Subhani- Senior Pharmaceutical professional"
PHOTO = os.path.join(eng.APP_DIR, "assets", "developer.png")
MANUAL = os.path.join(eng.APP_DIR, "docs", "e-Stamp_User_Manual.pdf")
RESAMPLE = getattr(Image, "Resampling", Image).LANCZOS


def log_error(text):
    try:
        with open(os.path.join(eng.APP_DIR, "estamp_error.log"), "a", encoding="utf-8") as fh:
            fh.write("[%s]\n%s\n" % (datetime.datetime.now().isoformat(" ", "seconds"), text))
    except Exception:
        pass


def open_path(path):
    """Open a file or folder with the Windows default program."""
    if not os.path.exists(path):
        messagebox.showwarning("Not found", "Cannot find:\n" + path)
        return
    if hasattr(os, "startfile"):
        os.startfile(path)
    else:
        webbrowser.open("file://" + path)


def load_photo(height):
    if not os.path.exists(PHOTO):
        return None
    im = Image.open(PHOTO).convert("RGB")
    r = height / float(im.height)
    im = im.resize((max(1, int(im.width * r)), height), RESAMPLE)
    return ImageTk.PhotoImage(im)


def to_int(text, name, minimum=0):
    try:
        v = int(str(text).strip())
    except ValueError:
        raise ValueError("%s must be a whole number." % name)
    if v < minimum:
        raise ValueError("%s must be at least %d." % (name, minimum))
    return v


def to_float(text, default):
    try:
        return float(str(text).strip())
    except ValueError:
        return default


def tk_font(pdf_font, px):
    fam = "Times" if pdf_font.startswith("Times") else ("Courier" if pdf_font.startswith("Courier") else "Helvetica")
    return (fam, -max(1, int(round(px))), "bold" if "Bold" in pdf_font else "normal")


# --------------------------------------------------------------------------
# Small reusable widgets
# --------------------------------------------------------------------------
class ColorButton(tk.Button):
    def __init__(self, master, var, command=None):
        super().__init__(master, width=10, command=self._pick)
        self.var, self.cmd = var, command
        self._sync()

    def _pick(self):
        c = colorchooser.askcolor(color=self.var.get(), title="Choose colour")
        if c and c[1]:
            self.var.set(c[1])
            self._sync()
            if self.cmd:
                self.cmd()

    def _sync(self):
        col = self.var.get()
        self.configure(bg=col, activebackground=col, text=col)


class LogBox(ttk.Frame):
    def __init__(self, master, height=7):
        super().__init__(master)
        self.t = tk.Text(self, height=height, state="disabled", wrap="word")
        sb = ttk.Scrollbar(self, command=self.t.yview)
        self.t.configure(yscrollcommand=sb.set)
        self.t.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def write(self, msg):
        self.t.configure(state="normal")
        self.t.insert("end", msg + "\n")
        self.t.see("end")
        self.t.configure(state="disabled")
        self.t.update_idletasks()


class SecurityFrame(ttk.LabelFrame):
    def __init__(self, master):
        super().__init__(master, text="Security of output PDF")
        self.mode = tk.StringVar(value="printable")
        self.pw = tk.StringVar()
        ttk.Radiobutton(self, text="Printable copy", variable=self.mode, value="printable").grid(row=0, column=0, sticky="w", padx=6)
        ttk.Radiobutton(self, text="Non-printable (print disabled)", variable=self.mode, value="non_printable").grid(row=0, column=1, sticky="w", padx=6)
        ttk.Label(self, text="Owner password (blank = random):").grid(row=1, column=0, sticky="e", padx=6, pady=2)
        ttk.Entry(self, textvariable=self.pw, width=22).grid(row=1, column=1, sticky="w", padx=6)
        ttk.Label(self, text="Screenshot blocking is not possible in a PDF.", foreground="#666").grid(row=2, column=0, columnspan=2, sticky="w", padx=6, pady=(0, 4))

    def get(self):
        return {"mode": self.mode.get(), "owner_password": self.pw.get().strip()}


class SeqFormat(ttk.LabelFrame):
    """Number format + position + font, shared by Sequences and Batch Sequences."""

    def __init__(self, master, on_change=None):
        super().__init__(master, text="Number format and position")
        self.on_change = on_change
        yy = datetime.date.today().strftime("%y")
        self.prefix = tk.StringVar(value="")
        self.digits = tk.StringVar(value="4")
        self.suffix = tk.StringVar(value="/" + yy)
        self.anchor = tk.StringVar(value="top-right")
        self.margin = tk.StringVar(value="10")
        self.font = tk.StringVar(value="Helvetica-Bold")
        self.size = tk.StringVar(value="12")
        self.color = tk.StringVar(value="#000000")
        r = 0
        for label, var, w in (("Prefix", self.prefix, 12), ("Digits (zero padded)", self.digits, 6), ("Suffix", self.suffix, 12)):
            ttk.Label(self, text=label).grid(row=r, column=0, sticky="e", padx=6, pady=2)
            e = ttk.Entry(self, textvariable=var, width=w)
            e.grid(row=r, column=1, sticky="w")
            var.trace_add("write", self._changed)
            r += 1
        ttk.Label(self, text="Position").grid(row=r, column=0, sticky="e", padx=6, pady=2)
        ttk.Combobox(self, textvariable=self.anchor, values=eng.SEQ_POSITIONS, state="readonly", width=14).grid(row=r, column=1, sticky="w")
        r += 1
        ttk.Label(self, text="Margin (mm)").grid(row=r, column=0, sticky="e", padx=6, pady=2)
        ttk.Entry(self, textvariable=self.margin, width=6).grid(row=r, column=1, sticky="w")
        r += 1
        ttk.Label(self, text="Font").grid(row=r, column=0, sticky="e", padx=6, pady=2)
        ttk.Combobox(self, textvariable=self.font, values=eng.FONTS, state="readonly", width=14).grid(row=r, column=1, sticky="w")
        r += 1
        ttk.Label(self, text="Font size").grid(row=r, column=0, sticky="e", padx=6, pady=2)
        ttk.Entry(self, textvariable=self.size, width=6).grid(row=r, column=1, sticky="w")
        r += 1
        ttk.Label(self, text="Colour").grid(row=r, column=0, sticky="e", padx=6, pady=2)
        ColorButton(self, self.color).grid(row=r, column=1, sticky="w")

    def _changed(self, *a):
        if self.on_change:
            self.on_change()

    def get(self):
        return {
            "prefix": self.prefix.get(),
            "digits": max(1, int(to_float(self.digits.get(), 4))),
            "suffix": self.suffix.get(),
            "anchor": self.anchor.get(),
            "margin_mm": to_float(self.margin.get(), 10),
            "font": self.font.get(),
            "size": to_float(self.size.get(), 12),
            "color": self.color.get(),
        }


def choose_pdfs(multiple=True):
    kw = dict(title="Select PDF file(s)", filetypes=[("PDF files", "*.pdf")])
    return list(filedialog.askopenfilenames(**kw)) if multiple else filedialog.askopenfilename(**kw)


class ScanDialog(tk.Toplevel):
    """Turn a scan of a physical stamp (stamped on white paper) into a transparent stamp."""

    def __init__(self, master, app, path):
        super().__init__(master)
        self.title("Import scanned stamp")
        self.app, self.path, self.rot = app, path, 0
        src = Image.open(path)
        src.load()
        self.src = ImageOps.exif_transpose(src).convert("RGB")
        self.small = self.src.copy()
        self.small.thumbnail((700, 700))
        self.thr = tk.IntVar(value=eng.suggest_threshold(self.src))
        self.soft = tk.IntVar(value=40)
        self.mode = tk.StringVar(value="original")
        self.color = tk.StringVar(value="#0033AA")
        self.speck = tk.BooleanVar(value=False)
        self.trim = tk.BooleanVar(value=True)
        self.name = tk.StringVar(value=os.path.splitext(os.path.basename(path))[0])
        self.wmm = tk.StringVar(value="40")
        self._tk = None

        ctl = ttk.Frame(self)
        ctl.pack(side="left", fill="y", padx=10, pady=10)
        ttk.Label(ctl, text="1. Remove white paper").pack(anchor="w")
        ttk.Label(ctl, text="Threshold (higher = keeps fainter ink)").pack(anchor="w")
        tk.Scale(ctl, from_=60, to=250, orient="horizontal", variable=self.thr, length=230,
                 command=lambda v: self.update_preview()).pack(anchor="w")
        ttk.Label(ctl, text="Edge softness").pack(anchor="w")
        tk.Scale(ctl, from_=5, to=120, orient="horizontal", variable=self.soft, length=230,
                 command=lambda v: self.update_preview()).pack(anchor="w")
        ttk.Checkbutton(ctl, text="Trim scanner edges", variable=self.trim, command=self.update_preview).pack(anchor="w")
        ttk.Checkbutton(ctl, text="Clean small specks", variable=self.speck, command=self.update_preview).pack(anchor="w")
        ttk.Button(ctl, text="Rotate 90 degrees", command=self.rotate).pack(anchor="w", pady=4)
        ttk.Label(ctl, text="2. Ink colour").pack(anchor="w", pady=(8, 0))
        ttk.Radiobutton(ctl, text="Keep scanned colour", variable=self.mode, value="original", command=self.update_preview).pack(anchor="w")
        row = ttk.Frame(ctl)
        row.pack(anchor="w")
        ttk.Radiobutton(row, text="Single colour", variable=self.mode, value="single", command=self.update_preview).pack(side="left")
        ColorButton(row, self.color, self.update_preview).pack(side="left", padx=6)
        ttk.Label(ctl, text="3. Save as stamp").pack(anchor="w", pady=(8, 0))
        r2 = ttk.Frame(ctl)
        r2.pack(anchor="w")
        ttk.Label(r2, text="Name").pack(side="left")
        ttk.Entry(r2, textvariable=self.name, width=20).pack(side="left", padx=4)
        r3 = ttk.Frame(ctl)
        r3.pack(anchor="w", pady=3)
        ttk.Label(r3, text="Width (mm)").pack(side="left")
        ttk.Entry(r3, textvariable=self.wmm, width=6).pack(side="left", padx=4)
        ttk.Button(ctl, text="Save stamp", command=self.save).pack(anchor="w", pady=8)
        right = ttk.LabelFrame(self, text="Preview (grey = transparent)")
        right.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        self.cv = tk.Canvas(right, width=460, height=440, bg="#cfd8e3", highlightthickness=0)
        self.cv.pack(padx=8, pady=8)
        self.update_preview()

    def opts(self):
        return dict(threshold=int(self.thr.get()), softness=int(self.soft.get()), mode=self.mode.get(),
                    color=self.color.get(), despeckle=self.speck.get(),
                    trim_pct=2.0 if self.trim.get() else 0, rotate=self.rot)

    def rotate(self):
        self.rot = (self.rot + 90) % 360
        self.update_preview()

    def update_preview(self):
        out = eng.clean_scanned_stamp(self.small, **self.opts())
        out.thumbnail((440, 420))
        self._tk = ImageTk.PhotoImage(out)
        self.cv.delete("all")
        self.cv.create_image(230, 220, image=self._tk)

    def save(self):
        name = self.name.get().strip()
        if not name:
            messagebox.showwarning("Stamp name", "Please give the stamp a name.", parent=self)
            return
        out = eng.clean_scanned_stamp(Image.open(self.path), max_side=2400, **self.opts())
        s = eng.save_image_stamp(name, out, max(5, to_float(self.wmm.get(), 40)))
        self.app.designer.refresh_list(select=s["name"])
        self.app.designer.load_into_form(s)
        self.app.stamps_changed()
        self.destroy()
        messagebox.showinfo("Saved", "Stamp '%s' saved. Select it in Stamp_Doc." % s["name"])


# --------------------------------------------------------------------------
# Tab 1: Stamp_Designer
# --------------------------------------------------------------------------
class DesignerTab(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        self.kind, self.image = "shape", ""
        self._tkimg = None

        left = ttk.Frame(self)
        left.pack(side="left", fill="y", padx=8, pady=8)
        ttk.Label(left, text="Saved stamps").pack(anchor="w")
        self.lb = tk.Listbox(left, width=26, height=20, exportselection=False)
        self.lb.pack(fill="y", expand=True)
        self.lb.bind("<<ListboxSelect>>", self.on_select)
        ttk.Button(left, text="New stamp", command=self.new_stamp).pack(fill="x", pady=(6, 0))
        ttk.Button(left, text="Delete selected", command=self.delete_stamp).pack(fill="x", pady=2)
        ttk.Button(left, text="Import scanned stamp...", command=self.import_scan).pack(fill="x", pady=2)
        ttk.Button(left, text="Upload ready image...", command=self.upload_image).pack(fill="x", pady=2)

        mid = ttk.LabelFrame(self, text="Stamp design")
        mid.pack(side="left", fill="y", padx=6, pady=8)
        self.name = tk.StringVar()
        self.shape = tk.StringVar()
        self.font = tk.StringVar(value="Helvetica-Bold")
        self.size = tk.StringVar(value="16")
        self.color = tk.StringVar(value="#CC0000")
        self.lw = tk.StringVar(value="2")
        self.wmm = tk.StringVar(value="40")
        self.hmm = tk.StringVar(value="40")
        self.angle = tk.StringVar(value="0")
        self.kind_lbl = ttk.Label(mid, text="", foreground="#666")
        self.kind_lbl.grid(row=0, column=0, columnspan=2, sticky="w", padx=6)
        rows = [("Stamp name", ttk.Entry(mid, textvariable=self.name, width=26))]
        self.shape_cb = ttk.Combobox(mid, textvariable=self.shape, state="readonly", width=24,
                                     values=[eng.SHAPE_LABELS[s] for s in eng.SHAPES])
        rows.append(("Shape", self.shape_cb))
        self.text = tk.Text(mid, width=24, height=4)
        self.text.bind("<KeyRelease>", lambda e: self.redraw())
        rows.append(("Text (one line per row)", self.text))
        rows.append(("Font", ttk.Combobox(mid, textvariable=self.font, values=eng.FONTS, state="readonly", width=24)))
        rows.append(("Font size", ttk.Entry(mid, textvariable=self.size, width=8)))
        rows.append(("Colour", ColorButton(mid, self.color, self.redraw)))
        rows.append(("Line width", ttk.Entry(mid, textvariable=self.lw, width=8)))
        rows.append(("Width (mm)", ttk.Entry(mid, textvariable=self.wmm, width=8)))
        rows.append(("Height (mm)", ttk.Entry(mid, textvariable=self.hmm, width=8)))
        rows.append(("Angle (degrees)", ttk.Entry(mid, textvariable=self.angle, width=8)))
        for i, (lab, w) in enumerate(rows, start=1):
            ttk.Label(mid, text=lab).grid(row=i, column=0, sticky="ne", padx=6, pady=3)
            w.grid(row=i, column=1, sticky="w", padx=4, pady=3)
        for v in (self.shape, self.font, self.size, self.lw, self.wmm, self.hmm):
            v.trace_add("write", lambda *a: self.redraw())
        ttk.Button(mid, text="Save stamp", command=self.save).grid(row=len(rows) + 1, column=0, columnspan=2, pady=10)

        right = ttk.LabelFrame(self, text="Preview (angle not shown)")
        right.pack(side="left", fill="both", expand=True, padx=6, pady=8)
        self.cv = tk.Canvas(right, width=380, height=340, bg="white", highlightthickness=1, highlightbackground="#bbb")
        self.cv.pack(padx=8, pady=8)

        self.refresh_list()
        if self.lb.size():
            self.lb.selection_set(0)
            self.on_select()

    # --- helpers
    def _shape_key(self):
        lab = self.shape.get()
        for k, v in eng.SHAPE_LABELS.items():
            if v == lab:
                return k
        return "rectangle"

    def collect(self):
        s = eng.new_stamp(self.name.get().strip())
        s.update(
            kind=self.kind, image=self.image, shape=self._shape_key(),
            lines=self.text.get("1.0", "end").splitlines(), font=self.font.get(),
            font_size=to_float(self.size.get(), 14), color=self.color.get(),
            line_width=to_float(self.lw.get(), 2), width_mm=max(5, to_float(self.wmm.get(), 40)),
            height_mm=max(5, to_float(self.hmm.get(), 40)), angle=to_float(self.angle.get(), 0))
        return s

    def load_into_form(self, s):
        self.kind, self.image = s.get("kind", "shape"), s.get("image", "")
        self.name.set(s["name"])
        self.shape.set(eng.SHAPE_LABELS.get(s.get("shape", "rectangle"), "Rectangle"))
        self.text.delete("1.0", "end")
        self.text.insert("1.0", "\n".join(s.get("lines", [])))
        self.font.set(s.get("font", "Helvetica-Bold"))
        self.size.set(str(s.get("font_size", 14)))
        self.color.set(s.get("color", "#CC0000"))
        self.lw.set(str(s.get("line_width", 2)))
        self.wmm.set(str(s.get("width_mm", 40)))
        self.hmm.set(str(s.get("height_mm", 40)))
        self.angle.set(str(s.get("angle", 0)))
        self.kind_lbl.configure(text=("Image stamp: " + self.image) if self.kind == "image" else "Shape / text stamp")
        self.redraw()

    def refresh_list(self, select=None):
        self.lb.delete(0, "end")
        names = eng.list_stamps()
        for n in names:
            self.lb.insert("end", n)
        if select in names:
            self.lb.selection_clear(0, "end")
            self.lb.selection_set(names.index(select))

    # --- actions
    def on_select(self, *a):
        sel = self.lb.curselection()
        if sel:
            self.load_into_form(eng.load_stamp(self.lb.get(sel[0])))

    def new_stamp(self):
        self.lb.selection_clear(0, "end")
        self.load_into_form(eng.new_stamp(""))

    def save(self):
        s = self.collect()
        if not s["name"]:
            messagebox.showwarning("Stamp name", "Please give the stamp a name.")
            return
        eng.save_stamp(s)
        self.refresh_list(select=s["name"])
        self.app.stamps_changed()
        messagebox.showinfo("Saved", "Stamp '%s' saved." % s["name"])

    def delete_stamp(self):
        sel = self.lb.curselection()
        if sel and messagebox.askyesno("Delete", "Delete stamp '%s'?" % self.lb.get(sel[0])):
            eng.delete_stamp(self.lb.get(sel[0]))
            self.refresh_list()
            self.app.stamps_changed()
            self.new_stamp()

    def import_scan(self):
        p = filedialog.askopenfilename(title="Select the scan of your stamp (stamped on white paper)",
                                       filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.tif *.tiff")])
        if p:
            ScanDialog(self.winfo_toplevel(), self.app, p)

    def upload_image(self):
        p = filedialog.askopenfilename(title="Select company image (logo / seal)",
                                       filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.gif")])
        if not p:
            return
        name = simpledialog.askstring("Stamp name", "Name for this image stamp:",
                                      initialvalue=os.path.splitext(os.path.basename(p))[0])
        if not name:
            return
        s = eng.import_image_stamp(name.strip(), p, 40)
        self.refresh_list(select=s["name"])
        self.load_into_form(s)
        self.app.stamps_changed()

    def redraw(self):
        cv = self.cv
        cv.delete("all")
        s = self.collect()
        w, h = eng.stamp_size(s)
        sc = min(340.0 / w, 290.0 / h, 6.0)
        cx, cy = 190, 170
        if s["kind"] == "image":
            try:
                im = Image.open(eng.image_abs_path(s)).convert("RGBA").resize((max(1, int(w * sc)), max(1, int(h * sc))), RESAMPLE)
                self._tkimg = ImageTk.PhotoImage(im)
                cv.create_image(cx, cy, image=self._tkimg)
            except Exception:
                cv.create_text(cx, cy, text="(image not found)")
            return
        col, lw = s["color"], max(1, s["line_width"] * sc)
        for p in eng.shape_primitives(s):
            x0, y0, x1, y1 = cx + p[1] * sc, cy - p[4] * sc, cx + p[3] * sc, cy - p[2] * sc
            if p[0] == "oval":
                cv.create_oval(x0, y0, x1, y1, outline=col, width=lw)
            elif p[0] == "rect":
                cv.create_rectangle(x0, y0, x1, y1, outline=col, width=lw)
            else:
                r = p[5] * sc
                pts = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1,
                       x1 - r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]
                cv.create_polygon(pts, smooth=True, fill="", outline=col, width=lw)
        for text, fn, sz, dy in eng.layout(s):
            cv.create_text(cx, cy - (dy + 0.36 * sz) * sc, text=text, fill=col,
                           font=tk_font(fn, sz * sc), anchor="center")


# --------------------------------------------------------------------------
# Tab 2: Stamp_Doc
# --------------------------------------------------------------------------
class DocTab(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        self.files = []
        self.fx, self.fy = 0.5, 0.5
        self.page_w, self.page_h = 595.28, 841.89

        left = ttk.Frame(self)
        left.pack(side="left", fill="both", expand=True, padx=8, pady=8)
        right = ttk.Frame(self)
        right.pack(side="left", fill="y", padx=8, pady=8)

        fr = ttk.LabelFrame(left, text="1. PDF files to stamp (originals are never changed)")
        fr.pack(fill="both", expand=True)
        self.lb = tk.Listbox(fr, height=6, selectmode="extended")
        self.lb.pack(fill="both", expand=True, padx=6, pady=6)
        bt = ttk.Frame(fr)
        bt.pack(fill="x", padx=6, pady=(0, 6))
        ttk.Button(bt, text="Add PDFs...", command=self.add_files).pack(side="left")
        ttk.Button(bt, text="Remove selected", command=self.remove_files).pack(side="left", padx=4)
        ttk.Button(bt, text="Clear", command=self.clear_files).pack(side="left")

        fs = ttk.LabelFrame(left, text="2. Stamp and pages")
        fs.pack(fill="x", pady=6)
        self.stamp_var = tk.StringVar()
        ttk.Label(fs, text="Stamp").grid(row=0, column=0, padx=6, pady=4, sticky="e")
        self.stamp_cb = ttk.Combobox(fs, textvariable=self.stamp_var, state="readonly", width=30)
        self.stamp_cb.grid(row=0, column=1, sticky="w")
        self.stamp_cb.bind("<<ComboboxSelected>>", lambda e: self.draw_free())
        self.pages = tk.StringVar(value="all")
        ttk.Label(fs, text="Pages (all, or e.g. 1,3-5)").grid(row=1, column=0, padx=6, pady=4, sticky="e")
        ttk.Entry(fs, textvariable=self.pages, width=14).grid(row=1, column=1, sticky="w")
        self.scale = tk.StringVar(value="100")
        ttk.Label(fs, text="Size (% of designed size)").grid(row=2, column=0, padx=6, pady=4, sticky="e")
        ttk.Entry(fs, textvariable=self.scale, width=8).grid(row=2, column=1, sticky="w")
        self.scale.trace_add("write", lambda *a: self.draw_free())

        fp = ttk.LabelFrame(left, text="3. Stamp location")
        fp.pack(fill="x")
        self.mode = tk.StringVar(value="fixed")
        self.anchor = tk.StringVar(value="top-right")
        self.margin = tk.StringVar(value="10")
        ttk.Radiobutton(fp, text="Fixed position", variable=self.mode, value="fixed").grid(row=0, column=0, sticky="w", padx=6)
        ttk.Combobox(fp, textvariable=self.anchor, values=eng.FIXED_POSITIONS, state="readonly", width=14).grid(row=0, column=1, sticky="w")
        ttk.Label(fp, text="Margin (mm)").grid(row=0, column=2, padx=4)
        ttk.Entry(fp, textvariable=self.margin, width=5).grid(row=0, column=3, sticky="w")
        ttk.Radiobutton(fp, text="Free position - click on the page", variable=self.mode, value="free").grid(row=1, column=0, columnspan=2, sticky="w", padx=6, pady=4)
        self.cv = tk.Canvas(fp, width=150, height=212, bg="white", highlightthickness=1, highlightbackground="#888")
        self.cv.grid(row=1, column=2, columnspan=3, rowspan=2, padx=8, pady=4)
        self.cv.bind("<Button-1>", self.on_click)

        # right column
        fe = ttk.LabelFrame(right, text="Optional text added inside the stamp")
        fe.pack(fill="x")
        self.use_date, self.use_user, self.use_copy = tk.BooleanVar(), tk.BooleanVar(), tk.BooleanVar()
        self.date_fmt = tk.StringVar(value="%d-%m-%Y")
        self.user = tk.StringVar(value=getpass.getuser())
        self.copy_no = tk.StringVar()
        for r, (txt, flag, var, w) in enumerate((("Date", self.use_date, self.date_fmt, 12),
                                                 ("User name", self.use_user, self.user, 16),
                                                 ("Copy no.", self.use_copy, self.copy_no, 10))):
            ttk.Checkbutton(fe, text=txt, variable=flag).grid(row=r, column=0, sticky="w", padx=6, pady=2)
            ttk.Entry(fe, textvariable=var, width=w).grid(row=r, column=1, sticky="w", padx=4)
        self.security = SecurityFrame(right)
        self.security.pack(fill="x", pady=8)
        fo = ttk.LabelFrame(right, text="Save location")
        fo.pack(fill="x")
        self.out_dir = tk.StringVar()
        self.suffix = tk.StringVar(value="_stamped")
        ttk.Entry(fo, textvariable=self.out_dir, width=30).grid(row=0, column=0, padx=6, pady=4)
        ttk.Button(fo, text="Browse...", command=lambda: self.out_dir.set(filedialog.askdirectory() or self.out_dir.get())).grid(row=0, column=1)
        ttk.Label(fo, text="Blank folder = same folder as original", foreground="#666").grid(row=1, column=0, columnspan=2, sticky="w", padx=6)
        ttk.Label(fo, text="File name suffix").grid(row=2, column=0, sticky="e", padx=6, pady=4)
        ttk.Entry(fo, textvariable=self.suffix, width=14).grid(row=2, column=1, sticky="w")
        ttk.Button(right, text="Stamp PDFs", command=self.run).pack(pady=10, ipadx=16, ipady=4)
        self.log = LogBox(right, height=7)
        self.log.pack(fill="both", expand=True)

        self.refresh_stamps()

    # --- file list
    def add_files(self):
        for p in choose_pdfs():
            if p not in self.files:
                self.files.append(p)
                self.lb.insert("end", p)
        self.update_page_size()

    def remove_files(self):
        for i in reversed(self.lb.curselection()):
            self.lb.delete(i)
            del self.files[i]
        self.update_page_size()

    def clear_files(self):
        self.lb.delete(0, "end")
        self.files = []
        self.update_page_size()

    def update_page_size(self):
        if self.files:
            try:
                self.page_w, self.page_h = eng.first_page_size(self.files[0])
            except Exception:
                pass
        self.draw_free()

    def _pct(self):
        return min(500.0, max(10.0, to_float(self.scale.get(), 100.0))) / 100.0

    # --- free placement canvas
    def draw_free(self):
        cw = 150
        ch = int(cw * self.page_h / self.page_w)
        self.cv.configure(height=ch)
        self.cv.delete("all")
        try:
            s = eng.scale_stamp(eng.load_stamp(self.stamp_var.get()), self._pct())
            w, h = eng.stamp_size(s)
            bw, bh = eng._rot_bbox(w, h, float(s.get("angle", 0)))
        except Exception:
            bw, bh = 40 * eng.MM, 40 * eng.MM
        k = cw / self.page_w
        cx, cy = self.fx * cw, (1 - self.fy) * ch
        self.cv.create_rectangle(cx - bw * k / 2, cy - bh * k / 2, cx + bw * k / 2, cy + bh * k / 2, outline="#CC0000", fill="#FFD9D9")

    def on_click(self, ev):
        ch = int(self.cv["height"])
        self.fx = min(1.0, max(0.0, ev.x / 150.0))
        self.fy = min(1.0, max(0.0, 1 - ev.y / float(ch)))
        self.mode.set("free")
        self.draw_free()

    def refresh_stamps(self):
        names = eng.list_stamps()
        self.stamp_cb.configure(values=names)
        if self.stamp_var.get() not in names:
            self.stamp_var.set(names[0] if names else "")
        self.draw_free()

    # --- run
    def run(self):
        try:
            if not self.files:
                raise ValueError("Add at least one PDF file.")
            if not self.stamp_var.get():
                raise ValueError("Create or select a stamp first.")
            stamp = eng.scale_stamp(eng.load_stamp(self.stamp_var.get()), self._pct())
            if self.mode.get() == "free":
                pos = {"mode": "free", "fx": self.fx, "fy": self.fy}
            else:
                pos = {"mode": "fixed", "anchor": self.anchor.get(), "margin_mm": to_float(self.margin.get(), 10)}
            extras = eng.build_extra_lines(self.use_date.get(), self.date_fmt.get(), self.use_user.get(),
                                           self.user.get(), self.use_copy.get(), self.copy_no.get())
            sec = self.security.get()
            done = 0
            for src in self.files:
                out_dir = self.out_dir.get().strip() or os.path.dirname(src)
                dst = os.path.join(out_dir, os.path.splitext(os.path.basename(src))[0] + self.suffix.get() + ".pdf")
                overwrite = False
                if os.path.exists(dst):
                    if not messagebox.askyesno("File exists", "Overwrite?\n" + dst):
                        self.log.write("Skipped: " + dst)
                        continue
                    overwrite = True
                try:
                    info = eng.stamp_pdf(src, dst, stamp, pos, self.pages.get(), extras, sec, overwrite)
                    msg = "OK  %s  (%d of %d pages stamped)" % (dst, info["stamped"], info["pages"])
                    if info["owner_password"]:
                        msg += "  owner password: " + info["owner_password"]
                    self.log.write(msg)
                    done += 1
                except Exception as e:
                    self.log.write("FAILED  %s : %s" % (os.path.basename(src), e))
            self.log.write("Finished: %d of %d file(s) stamped." % (done, len(self.files)))
        except Exception as e:
            messagebox.showwarning("Stamp PDFs", str(e))


# --------------------------------------------------------------------------
# Tab 3: Sequences
# --------------------------------------------------------------------------
class SeqTab(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master)
        self.n_pages = 0
        left = ttk.Frame(self)
        left.pack(side="left", fill="both", expand=True, padx=8, pady=8)
        fr = ttk.LabelFrame(left, text="1. Workbook PDF (usually already Master-stamped)")
        fr.pack(fill="x")
        self.src = tk.StringVar()
        ttk.Entry(fr, textvariable=self.src, width=55).grid(row=0, column=0, padx=6, pady=6)
        ttk.Button(fr, text="Browse...", command=self.pick).grid(row=0, column=1, padx=4)
        self.pages_lbl = ttk.Label(fr, text="Pages in file: -")
        self.pages_lbl.grid(row=1, column=0, sticky="w", padx=6, pady=(0, 6))

        fn = ttk.LabelFrame(left, text="2. Sequence")
        fn.pack(fill="x", pady=8)
        self.start = tk.StringVar(value="1")
        self.sets = tk.StringVar(value="4")
        ttk.Label(fn, text="Start number").grid(row=0, column=0, sticky="e", padx=6, pady=3)
        ttk.Entry(fn, textvariable=self.start, width=10).grid(row=0, column=1, sticky="w")
        ttk.Label(fn, text="Number of sets").grid(row=1, column=0, sticky="e", padx=6, pady=3)
        ttk.Entry(fn, textvariable=self.sets, width=10).grid(row=1, column=1, sticky="w")
        self.summary = ttk.Label(fn, text="", justify="left", foreground="#003366")
        self.summary.grid(row=2, column=0, columnspan=2, sticky="w", padx=6, pady=6)
        self.start.trace_add("write", lambda *a: self.update_summary())
        self.sets.trace_add("write", lambda *a: self.update_summary())

        fo = ttk.LabelFrame(left, text="3. Output PDF")
        fo.pack(fill="x")
        self.dst = tk.StringVar()
        ttk.Entry(fo, textvariable=self.dst, width=55).grid(row=0, column=0, padx=6, pady=6)
        ttk.Button(fo, text="Save as...", command=self.pick_dst).grid(row=0, column=1, padx=4)
        self.security = SecurityFrame(left)
        self.security.pack(fill="x", pady=8)
        ttk.Button(left, text="Create sequenced PDF", command=self.run).pack(pady=4, ipadx=16, ipady=4)
        self.log = LogBox(left, height=6)
        self.log.pack(fill="both", expand=True)

        self.fmt = SeqFormat(self, self.update_summary)
        self.fmt.pack(side="left", fill="y", padx=8, pady=8)
        self.update_summary()

    def pick(self):
        p = choose_pdfs(False)
        if not p:
            return
        self.src.set(p)
        try:
            self.n_pages = eng.page_count(p)
            self.pages_lbl.configure(text="Pages in file: %d" % self.n_pages)
        except Exception as e:
            self.n_pages = 0
            messagebox.showwarning("PDF", str(e))
        self.dst.set(os.path.splitext(p)[0] + "_sequenced.pdf")
        self.update_summary()

    def pick_dst(self):
        p = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF files", "*.pdf")])
        if p:
            self.dst.set(p)

    def update_summary(self):
        try:
            st, n = int(self.start.get()), int(self.sets.get())
            f = self.fmt.get()
            end = st + n - 1
            total = self.n_pages * n
            self.summary.configure(text="End number (automatic): %d\nFirst: %s    Last: %s\nOutput pages: %s" % (
                end, eng.format_number(f, st), eng.format_number(f, end), total if self.n_pages else "-"))
        except Exception:
            self.summary.configure(text="")

    def run(self):
        try:
            src, dst = self.src.get().strip(), self.dst.get().strip()
            if not src or not dst:
                raise ValueError("Select the workbook PDF and the output file.")
            cfg = self.fmt.get()
            cfg["start"] = to_int(self.start.get(), "Start number", 0)
            cfg["sets"] = to_int(self.sets.get(), "Number of sets", 1)
            overwrite = False
            if os.path.exists(dst):
                if not messagebox.askyesno("File exists", "Overwrite?\n" + dst):
                    return
                overwrite = True
            info = eng.sequence_pdf(src, dst, cfg, self.security.get(), overwrite)
            self.log.write("OK  %s" % dst)
            self.log.write("%d sets x %d pages = %d pages, numbered %s to %s" % (
                info["sets"], info["pages_per_set"], info["total_pages"], info["first"], info["last"]))
            if info["owner_password"]:
                self.log.write("Owner password: " + info["owner_password"])
        except Exception as e:
            messagebox.showwarning("Sequences", str(e))


# --------------------------------------------------------------------------
# Tab 4: Batch Sequences
# --------------------------------------------------------------------------
class BatchTab(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master)
        self.rows = []
        left = ttk.Frame(self)
        left.pack(side="left", fill="both", expand=True, padx=8, pady=8)
        fr = ttk.LabelFrame(left, text="1. Workbook PDFs")
        fr.pack(fill="both", expand=True)
        cols = ("file", "pages", "start", "sets", "end")
        self.tv = ttk.Treeview(fr, columns=cols, show="headings", height=8, selectmode="browse")
        for c, t, w in (("file", "File", 240), ("pages", "Pages", 55), ("start", "Start", 90), ("sets", "Sets", 55), ("end", "End", 90)):
            self.tv.heading(c, text=t)
            self.tv.column(c, width=w, anchor="w" if c == "file" else "center")
        self.tv.pack(fill="both", expand=True, padx=6, pady=6)
        self.tv.bind("<<TreeviewSelect>>", self.on_select)
        bt = ttk.Frame(fr)
        bt.pack(fill="x", padx=6, pady=(0, 6))
        ttk.Button(bt, text="Add PDFs...", command=self.add).pack(side="left")
        ttk.Button(bt, text="Remove selected", command=self.remove).pack(side="left", padx=4)
        ttk.Button(bt, text="Clear", command=self.clear).pack(side="left")

        fn = ttk.LabelFrame(left, text="2. Numbering - each workbook is independent")
        fn.pack(fill="x", pady=8)
        self.first = tk.StringVar(value="1")
        self.def_sets = tk.StringVar(value="4")
        self.e_start, self.e_end = tk.StringVar(), tk.StringVar()
        ttk.Label(fn, text="New files start at").grid(row=0, column=0, sticky="e", padx=6, pady=3)
        ttk.Entry(fn, textvariable=self.first, width=8).grid(row=0, column=1, sticky="w")
        ttk.Label(fn, text="with sets").grid(row=0, column=2, sticky="e", padx=6)
        ttk.Entry(fn, textvariable=self.def_sets, width=6).grid(row=0, column=3, sticky="w")
        ttk.Label(fn, text="Selected file: start").grid(row=1, column=0, sticky="e", padx=6, pady=4)
        ttk.Entry(fn, textvariable=self.e_start, width=8).grid(row=1, column=1, sticky="w")
        ttk.Label(fn, text="end").grid(row=1, column=2, sticky="e")
        ttk.Entry(fn, textvariable=self.e_end, width=6).grid(row=1, column=3, sticky="w")
        ttk.Button(fn, text="Apply to selected", command=self.apply_sel).grid(row=1, column=4, padx=6)
        ttk.Button(fn, text="Apply to all files", command=self.apply_all).grid(row=1, column=5)
        ttk.Label(fn, text="Example: A = 1 to 5, B = 3 to 7, C = 1 to 10 (sets = end - start + 1).", foreground="#666").grid(row=2, column=0, columnspan=6, sticky="w", padx=6)

        fo = ttk.LabelFrame(left, text="3. Output")
        fo.pack(fill="x")
        self.out_dir = tk.StringVar()
        self.suffix = tk.StringVar(value="_seq")
        self.merge = tk.BooleanVar(value=False)
        ttk.Label(fo, text="Folder").grid(row=0, column=0, sticky="e", padx=6, pady=3)
        ttk.Entry(fo, textvariable=self.out_dir, width=44).grid(row=0, column=1)
        ttk.Button(fo, text="Browse...", command=lambda: self.out_dir.set(filedialog.askdirectory() or self.out_dir.get())).grid(row=0, column=2, padx=4)
        ttk.Label(fo, text="Name suffix").grid(row=1, column=0, sticky="e", padx=6, pady=3)
        ttk.Entry(fo, textvariable=self.suffix, width=12).grid(row=1, column=1, sticky="w")
        ttk.Checkbutton(fo, text="Also combine all outputs into one PDF (batch_combined.pdf)", variable=self.merge).grid(row=2, column=0, columnspan=3, sticky="w", padx=6, pady=3)
        self.security = SecurityFrame(left)
        self.security.pack(fill="x", pady=8)
        ttk.Button(left, text="Create sequenced PDFs", command=self.run).pack(pady=4, ipadx=16, ipady=4)
        self.log = LogBox(left, height=5)
        self.log.pack(fill="both", expand=True)

        self.fmt = SeqFormat(self, self.recalc)
        self.fmt.pack(side="left", fill="y", padx=8, pady=8)

    def add(self):
        for p in choose_pdfs():
            try:
                n = eng.page_count(p)
            except Exception as e:
                messagebox.showwarning("PDF", "%s\n%s" % (os.path.basename(p), e))
                continue
            sets = int(to_float(self.def_sets.get(), 4))
            self.rows.append({"path": p, "pages": n, "start": int(to_float(self.first.get(), 1)), "sets": max(1, sets)})
        self.recalc()

    def remove(self):
        sel = self.tv.selection()
        if sel:
            del self.rows[self.tv.index(sel[0])]
            self.recalc()

    def clear(self):
        self.rows = []
        self.recalc()

    def recalc(self):
        try:
            f = self.fmt.get()
        except Exception:
            f = {"digits": 4}
        self.tv.delete(*self.tv.get_children())
        for r in self.rows:
            end = r["start"] + r["sets"] - 1
            self.tv.insert("", "end", values=(os.path.basename(r["path"]), r["pages"],
                           eng.format_number(f, r["start"]), r["sets"], eng.format_number(f, end)))

    def on_select(self, *a):
        sel = self.tv.selection()
        if sel:
            r = self.rows[self.tv.index(sel[0])]
            self.e_start.set(str(r["start"]))
            self.e_end.set(str(r["start"] + r["sets"] - 1))

    def _read_range(self):
        start = to_int(self.e_start.get(), "Start", 0)
        end = to_int(self.e_end.get(), "End", 0)
        if end < start:
            raise ValueError("End number must be the same as or greater than the start number.")
        return start, end - start + 1

    def apply_sel(self):
        sel = self.tv.selection()
        if not sel:
            messagebox.showinfo("Batch", "Select a file in the list first.")
            return
        try:
            start, sets = self._read_range()
        except ValueError as e:
            messagebox.showwarning("Batch", str(e))
            return
        r = self.rows[self.tv.index(sel[0])]
        r["start"], r["sets"] = start, sets
        self.recalc()

    def apply_all(self):
        try:
            start, sets = self._read_range()
        except ValueError as e:
            messagebox.showwarning("Batch", str(e))
            return
        for r in self.rows:
            r["start"], r["sets"] = start, sets
        self.recalc()

    def run(self):
        try:
            if not self.rows:
                raise ValueError("Add at least one PDF.")
            fmt, sec = self.fmt.get(), self.security.get()
            outs = []
            for r in self.rows:
                out_dir = self.out_dir.get().strip() or os.path.dirname(r["path"])
                dst = os.path.join(out_dir, os.path.splitext(os.path.basename(r["path"]))[0] + self.suffix.get() + ".pdf")
                overwrite = False
                if os.path.exists(dst):
                    if not messagebox.askyesno("File exists", "Overwrite?\n" + dst):
                        self.log.write("Skipped: " + dst)
                        continue
                    overwrite = True
                cfg = dict(fmt, start=r["start"], sets=r["sets"])
                try:
                    info = eng.sequence_pdf(r["path"], dst, cfg, sec, overwrite)
                    outs.append(dst)
                    msg = "OK  %s  (%s to %s, %d pages)" % (os.path.basename(dst), info["first"], info["last"], info["total_pages"])
                    if info["owner_password"]:
                        msg += "  owner password: " + info["owner_password"]
                    self.log.write(msg)
                except Exception as e:
                    self.log.write("FAILED  %s : %s" % (os.path.basename(r["path"]), e))
            if self.merge.get() and outs:
                merged = os.path.join(os.path.dirname(outs[0]), "batch_combined.pdf")
                eng.merge_pdfs(outs, merged, sec, overwrite=True)
                self.log.write("Combined: " + merged)
            self.log.write("Finished: %d of %d file(s)." % (len(outs), len(self.rows)))
        except Exception as e:
            messagebox.showwarning("Batch Sequences", str(e))


# --------------------------------------------------------------------------
# Tab 5: Merge_Edit
# --------------------------------------------------------------------------
class MergeTab(ttk.Frame):
    """Merge any number of PDFs and remove unwanted pages (specific, ranges, odd, even)."""

    def __init__(self, master, app):
        super().__init__(master)
        self.rows = []
        left = ttk.Frame(self)
        left.pack(side="left", fill="both", expand=True, padx=8, pady=8)
        right = ttk.Frame(self)
        right.pack(side="left", fill="y", padx=8, pady=8)

        fr = ttk.LabelFrame(left, text="1. PDF files (merged in this order)")
        fr.pack(fill="both", expand=True)
        self.tv = ttk.Treeview(fr, columns=("no", "file", "pages", "remove"), show="headings", height=11, selectmode="browse")
        for c, t, w in (("no", "#", 35), ("file", "File", 330), ("pages", "Pages", 55), ("remove", "Page rule", 150)):
            self.tv.heading(c, text=t)
            self.tv.column(c, width=w, anchor="w" if c == "file" else "center")
        self.tv.pack(fill="both", expand=True, padx=6, pady=6)
        self.tv.bind("<<TreeviewSelect>>", self.on_select)
        bt = ttk.Frame(fr)
        bt.pack(fill="x", padx=6, pady=(0, 6))
        for txt, cmd in (("Add PDFs...", self.add), ("Move up", lambda: self.move(-1)), ("Move down", lambda: self.move(1)),
                         ("Remove selected", self.remove), ("Clear", self.clear)):
            ttk.Button(bt, text=txt, command=cmd).pack(side="left", padx=(0, 4))
        self.log = LogBox(left, height=6)
        self.log.pack(fill="x", pady=(8, 0))

        fp = ttk.LabelFrame(right, text="2. Pages of the selected file")
        fp.pack(fill="x")
        self.sel_rm = tk.StringVar()
        self.sel_mode = tk.StringVar(value="remove")
        mr = ttk.Frame(fp)
        mr.pack(anchor="w", padx=8, pady=(6, 0))
        ttk.Radiobutton(mr, text="Remove these pages", variable=self.sel_mode, value="remove").pack(side="left", padx=(0, 10))
        ttk.Radiobutton(mr, text="Keep only these pages", variable=self.sel_mode, value="keep").pack(side="left")
        ttk.Entry(fp, textvariable=self.sel_rm, width=34).pack(anchor="w", padx=8, pady=(4, 2))
        q = ttk.Frame(fp)
        q.pack(anchor="w", padx=8)
        for txt, val in (("Odd", "odd"), ("Even", "even"), ("First", "1"), ("Last", "end")):
            ttk.Button(q, text=txt, width=7, command=lambda v=val: self.sel_rm.set(v)).pack(side="left", padx=(0, 4))
        q2 = ttk.Frame(fp)
        q2.pack(anchor="w", padx=8, pady=6)
        ttk.Button(q2, text="Apply to selected", command=self.apply_sel).pack(side="left", padx=(0, 4))
        ttk.Button(q2, text="Apply to all files", command=self.apply_all).pack(side="left")
        ttk.Label(fp, text="Examples:  2,5-7    odd    even    3-end    odd,10\nPage 1 = first page. 'end' = last page.", foreground="#666").pack(anchor="w", padx=8, pady=(0, 6))

        ff = ttk.LabelFrame(right, text="3. Pages of the merged result")
        ff.pack(fill="x", pady=8)
        self.final_rm = tk.StringVar()
        self.final_mode = tk.StringVar(value="remove")
        fm = ttk.Frame(ff)
        fm.pack(anchor="w", padx=8, pady=(6, 0))
        ttk.Radiobutton(fm, text="Remove these pages", variable=self.final_mode, value="remove").pack(side="left", padx=(0, 10))
        ttk.Radiobutton(fm, text="Keep only these pages", variable=self.final_mode, value="keep").pack(side="left")
        self.final_mode.trace_add("write", lambda *a: self.update_summary())
        ttk.Entry(ff, textvariable=self.final_rm, width=34).pack(anchor="w", padx=8, pady=6)
        ttk.Label(ff, text="Page numbers after merging (same examples).", foreground="#666").pack(anchor="w", padx=8, pady=(0, 6))
        self.final_rm.trace_add("write", lambda *a: self.update_summary())
        self.summary = ttk.Label(right, text="", foreground="#003366")
        self.summary.pack(anchor="w", pady=(0, 6))

        fo = ttk.LabelFrame(right, text="4. Output PDF")
        fo.pack(fill="x")
        self.dst = tk.StringVar()
        ttk.Entry(fo, textvariable=self.dst, width=34).grid(row=0, column=0, padx=6, pady=6)
        ttk.Button(fo, text="Save as...", command=self.pick_dst).grid(row=0, column=1, padx=4)
        self.security = SecurityFrame(right)
        self.security.pack(fill="x", pady=8)
        ttk.Button(right, text="Create PDF", command=self.run).pack(pady=4, ipadx=16, ipady=4)

    # --- list handling
    def refresh(self, select=None):
        self.tv.delete(*self.tv.get_children())
        for i, r in enumerate(self.rows):
            self.tv.insert("", "end", iid=str(i), values=(i + 1, os.path.basename(r["path"]), r["pages"], self._rule(r)))
        if select is not None and 0 <= select < len(self.rows):
            self.tv.selection_set(str(select))
        self.update_summary()

    @staticmethod
    def _rule(r):
        return "-" if not r["remove"] else "%s %s" % (r.get("mode", "remove"), r["remove"])

    def _sel(self):
        sel = self.tv.selection()
        return int(sel[0]) if sel else None

    def add(self):
        for p in choose_pdfs():
            try:
                n = eng.page_count(p)
            except Exception as e:
                messagebox.showwarning("PDF", "%s\n%s" % (os.path.basename(p), e))
                continue
            self.rows.append({"path": p, "pages": n, "remove": "", "mode": "remove"})
        if self.rows and not self.dst.get():
            self.dst.set(os.path.splitext(self.rows[0]["path"])[0] + "_merged.pdf")
        self.refresh()

    def move(self, delta):
        i = self._sel()
        if i is None or not 0 <= i + delta < len(self.rows):
            return
        self.rows[i], self.rows[i + delta] = self.rows[i + delta], self.rows[i]
        self.refresh(select=i + delta)

    def remove(self):
        i = self._sel()
        if i is not None:
            del self.rows[i]
            self.refresh()

    def clear(self):
        self.rows = []
        self.refresh()

    def on_select(self, *a):
        i = self._sel()
        if i is not None:
            self.sel_rm.set(self.rows[i]["remove"])
            self.sel_mode.set(self.rows[i].get("mode", "remove"))

    def apply_sel(self):
        i = self._sel()
        if i is None:
            messagebox.showinfo("Merge_Edit", "Select a file in the list first.")
            return
        try:
            eng.parse_removal(self.sel_rm.get(), self.rows[i]["pages"])
        except ValueError as e:
            messagebox.showwarning("Merge_Edit", str(e))
            return
        self.rows[i]["remove"] = self.sel_rm.get().strip()
        self.rows[i]["mode"] = self.sel_mode.get()
        self.refresh(select=i)

    def apply_all(self):
        skipped = []
        for r in self.rows:
            try:
                eng.parse_removal(self.sel_rm.get(), r["pages"])
                r["remove"] = self.sel_rm.get().strip()
                r["mode"] = self.sel_mode.get()
            except ValueError:
                skipped.append(os.path.basename(r["path"]))
        self.refresh(select=self._sel())
        if skipped:
            messagebox.showinfo("Merge_Edit", "Not applied (page numbers outside the file):\n" + "\n".join(skipped))

    def update_summary(self):
        try:
            total = sum(r["pages"] for r in self.rows)
            kept = sum(r["pages"] - len(eng.pages_to_drop(r["remove"], r.get("mode", "remove"), r["pages"])) for r in self.rows)
            out = kept - len(eng.pages_to_drop(self.final_rm.get(), self.final_mode.get(), kept))
            self.summary.configure(text="Pages in: %d   ->   pages out: %d" % (total, out))
        except ValueError as e:
            self.summary.configure(text="Check page entries: %s" % e)

    def pick_dst(self):
        p = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF files", "*.pdf")])
        if p:
            self.dst.set(p)

    def run(self):
        try:
            if not self.rows:
                raise ValueError("Add at least one PDF.")
            dst = self.dst.get().strip()
            if not dst:
                raise ValueError("Choose where to save the output PDF.")
            overwrite = False
            if os.path.exists(dst):
                if not messagebox.askyesno("File exists", "Overwrite?\n" + dst):
                    return
                overwrite = True
            info = eng.merge_edit([(r["path"], r["remove"], r.get("mode", "remove")) for r in self.rows], dst,
                                  self.final_rm.get(), self.security.get(), overwrite, self.final_mode.get())
            self.log.write("OK  %s" % dst)
            self.log.write("%d file(s), %d pages in, %d pages out" % (info["files"], info["input_pages"], info["output_pages"]))
            if info["owner_password"]:
                self.log.write("Owner password: " + info["owner_password"])
        except Exception as e:
            messagebox.showwarning("Merge_Edit", str(e))


# --------------------------------------------------------------------------
# Tab 6: Redact
# --------------------------------------------------------------------------
class RedactTab(ttk.Frame):
    """Black out areas or words for good (the page is redrawn as a picture)."""

    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        self.path, self.doc, self.page, self.n = "", None, 0, 0
        self.boxes, self.flat, self.last = {}, [], None
        self.dw = self.dh = 0
        self.tmp = None
        self._img = None
        self.x0 = self.y0 = 0

        left = ttk.Frame(self)
        left.pack(side="left", fill="both", expand=True, padx=8, pady=8)
        top = ttk.Frame(left)
        top.pack(fill="x")
        self.src = tk.StringVar()
        ttk.Entry(top, textvariable=self.src, width=46).pack(side="left")
        ttk.Button(top, text="Open PDF...", command=self.pick).pack(side="left", padx=4)
        nav = ttk.Frame(left)
        nav.pack(fill="x", pady=4)
        ttk.Button(nav, text="< Prev", command=lambda: self.goto(self.page - 1)).pack(side="left")
        self.page_lbl = ttk.Label(nav, text="No file open", width=18, anchor="center")
        self.page_lbl.pack(side="left", padx=6)
        ttk.Button(nav, text="Next >", command=lambda: self.goto(self.page + 1)).pack(side="left")
        ttk.Label(nav, text="Go to page").pack(side="left", padx=(14, 4))
        self.go_var = tk.StringVar()
        e = ttk.Entry(nav, textvariable=self.go_var, width=5)
        e.pack(side="left")
        e.bind("<Return>", lambda ev: self.goto(int(to_float(self.go_var.get(), 1)) - 1))
        self.cv = tk.Canvas(left, width=500, height=540, bg="#d9dee5", highlightthickness=1, highlightbackground="#888", cursor="crosshair")
        self.cv.pack(anchor="nw")
        self.cv.bind("<ButtonPress-1>", self.on_press)
        self.cv.bind("<B1-Motion>", self.on_drag)
        self.cv.bind("<ButtonRelease-1>", self.on_release)

        right = ttk.Frame(self)
        right.pack(side="left", fill="y", padx=8, pady=8)
        f1 = ttk.LabelFrame(right, text="1. Mark what to black out")
        f1.pack(fill="x")
        ttk.Label(f1, text="Drag with the mouse on the page to draw a box.", foreground="#666").pack(anchor="w", padx=6, pady=(4, 2))
        self.lb = tk.Listbox(f1, height=6, width=44, exportselection=False)
        self.lb.pack(padx=6, pady=2)
        b1 = ttk.Frame(f1)
        b1.pack(anchor="w", padx=6, pady=2)
        ttk.Button(b1, text="Delete selected", command=self.delete_sel).pack(side="left", padx=(0, 4))
        ttk.Button(b1, text="Clear this page", command=self.clear_page).pack(side="left", padx=(0, 4))
        ttk.Button(b1, text="Clear all", command=self.clear_all).pack(side="left")
        ttk.Button(f1, text="Copy last box to all pages", command=self.copy_last).pack(anchor="w", padx=6, pady=(2, 6))
        f2 = ttk.LabelFrame(right, text="2. Or find words (every page)")
        f2.pack(fill="x", pady=8)
        self.find_var = tk.StringVar()
        self.case = tk.BooleanVar(value=False)
        r = ttk.Frame(f2)
        r.pack(anchor="w", padx=6, pady=(6, 2))
        ttk.Entry(r, textvariable=self.find_var, width=28).pack(side="left")
        ttk.Button(r, text="Mark all", command=self.find).pack(side="left", padx=4)
        ttk.Checkbutton(f2, text="Match upper/lower case", variable=self.case).pack(anchor="w", padx=6)
        self.find_lbl = ttk.Label(f2, text="Works on PDFs that contain real text. For scans, draw boxes.", foreground="#666", wraplength=330)
        self.find_lbl.pack(anchor="w", padx=6, pady=(2, 6))
        f3 = ttk.LabelFrame(right, text="3. Save")
        f3.pack(fill="x")
        self.dpi = tk.StringVar(value="200")
        self.strip = tk.BooleanVar(value=True)
        self.use_ocr = tk.BooleanVar(value=False)
        r2 = ttk.Frame(f3)
        r2.pack(anchor="w", padx=6, pady=(6, 2))
        ttk.Label(r2, text="Picture quality (dpi)").pack(side="left")
        ttk.Combobox(r2, textvariable=self.dpi, values=["150", "200", "300"], state="readonly", width=6).pack(side="left", padx=6)
        ttk.Checkbutton(f3, text="Remove document properties (author, title...)", variable=self.strip).pack(anchor="w", padx=6)
        ttk.Checkbutton(f3, text="Keep redacted pages searchable (OCR, needs Tesseract)", variable=self.use_ocr).pack(anchor="w", padx=6)
        self.dst = tk.StringVar()
        r3 = ttk.Frame(f3)
        r3.pack(anchor="w", padx=6, pady=6)
        ttk.Entry(r3, textvariable=self.dst, width=34).pack(side="left")
        ttk.Button(r3, text="Save as...", command=self.pick_dst).pack(side="left", padx=4)
        ttk.Button(right, text="Create redacted PDF", command=self.run).pack(pady=8, ipadx=12, ipady=3)
        self.log = LogBox(right, height=5)
        self.log.pack(fill="both", expand=True)

    # --- file and page
    def pick(self):
        p = choose_pdfs(False)
        if p:
            self.load(p)

    def load(self, p):
        try:
            doc = X.open_pdfium(p)
        except Exception as e:
            messagebox.showwarning("Redact", str(e))
            return
        if self.doc is not None:
            X._close(self.doc)
        self.doc, self.path, self.n, self.page = doc, p, len(doc), 0
        self.src.set(p)
        self.dst.set(os.path.splitext(p)[0] + "_redacted.pdf")
        self.boxes, self.last = {}, None
        self.refresh_all()

    def goto(self, i):
        if self.doc is not None and 0 <= i < self.n:
            self.page = i
            self.refresh_all()

    def refresh_all(self):
        self.lb.delete(0, "end")
        self.flat = []
        for pg in sorted(self.boxes):
            for j, b in enumerate(self.boxes[pg]):
                self.flat.append((pg, j))
                self.lb.insert("end", "Page %d  box %d   (%d%%,%d%%) to (%d%%,%d%%)" % (
                    pg + 1, j + 1, b[0] * 100, b[1] * 100, b[2] * 100, b[3] * 100))
        self.cv.delete("all")
        if self.doc is None:
            self.page_lbl.configure(text="No file open")
            return
        try:
            img = X.render_preview(self.doc, self.page, 500, 540)
        except Exception as e:
            messagebox.showwarning("Redact", str(e))
            return
        self.dw, self.dh = img.size
        self._img = ImageTk.PhotoImage(img)
        self.cv.configure(width=self.dw, height=self.dh)
        self.cv.create_image(0, 0, image=self._img, anchor="nw")
        for b in self.boxes.get(self.page, []):
            self.cv.create_rectangle(b[0] * self.dw, b[1] * self.dh, b[2] * self.dw, b[3] * self.dh,
                                     fill="#000000", stipple="gray50", outline="#cc0000", width=2)
        self.page_lbl.configure(text="Page %d of %d" % (self.page + 1, self.n))

    # --- drawing boxes
    def _clamp(self, x, y):
        return min(max(x, 0), self.dw), min(max(y, 0), self.dh)

    def on_press(self, ev):
        if self.doc is None:
            return
        self.x0, self.y0 = self._clamp(ev.x, ev.y)
        self.tmp = self.cv.create_rectangle(self.x0, self.y0, self.x0, self.y0, outline="#cc0000", width=2, dash=(4, 2))

    def on_drag(self, ev):
        if self.tmp is None:
            return
        x, y = self._clamp(ev.x, ev.y)
        self.cv.coords(self.tmp, self.x0, self.y0, x, y)

    def on_release(self, ev):
        if self.tmp is None:
            return
        x, y = self._clamp(ev.x, ev.y)
        self.cv.delete(self.tmp)
        self.tmp = None
        if abs(x - self.x0) < 5 or abs(y - self.y0) < 5:
            return
        box = (min(x, self.x0) / self.dw, min(y, self.y0) / self.dh, max(x, self.x0) / self.dw, max(y, self.y0) / self.dh)
        self.boxes.setdefault(self.page, []).append(box)
        self.last = (self.page, box)
        self.refresh_all()

    def delete_sel(self):
        sel = self.lb.curselection()
        if sel:
            pg, j = self.flat[sel[0]]
            del self.boxes[pg][j]
            if not self.boxes[pg]:
                del self.boxes[pg]
            self.refresh_all()

    def clear_page(self):
        self.boxes.pop(self.page, None)
        self.refresh_all()

    def clear_all(self):
        self.boxes, self.last = {}, None
        self.refresh_all()

    def copy_last(self):
        if not self.last or self.doc is None:
            messagebox.showinfo("Redact", "Draw a box first.")
            return
        for pg in range(self.n):
            lst = self.boxes.setdefault(pg, [])
            if self.last[1] not in lst:
                lst.append(self.last[1])
        self.refresh_all()

    def find(self):
        if self.doc is None:
            messagebox.showinfo("Redact", "Open a PDF first.")
            return
        word = self.find_var.get().strip()
        if not word:
            return
        try:
            hits = X.find_text_boxes(self.doc, word, self.case.get())
        except Exception as e:
            messagebox.showwarning("Redact", "Search failed: %s" % e)
            return
        total = 0
        for pg, lst in hits.items():
            cur = self.boxes.setdefault(pg, [])
            for b in lst:
                if b not in cur:
                    cur.append(b)
                    total += 1
        self.find_lbl.configure(text="Marked %d place(s) on %d page(s). Check them on the pages." % (total, len(hits))
                                if total else "Not found. (Scanned pages have no text - draw boxes instead.)")
        self.refresh_all()

    # --- save
    def pick_dst(self):
        p = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF files", "*.pdf")])
        if p:
            self.dst.set(p)

    def run(self):
        try:
            if not self.path:
                raise ValueError("Open a PDF first.")
            if not self.boxes:
                raise ValueError("Mark at least one area or word first.")
            dst = self.dst.get().strip()
            if not dst:
                raise ValueError("Choose the output file.")
            overwrite = False
            if os.path.exists(dst):
                if not messagebox.askyesno("File exists", "Overwrite?\n" + dst):
                    return
                overwrite = True
            ocr = None
            if self.use_ocr.get():
                exe = X.find_tesseract(self.app.tess_var.get())
                if not exe:
                    raise ValueError("OCR needs Tesseract. Open the OCR_Scan tab and press 'Check Tesseract', or untick this option.")
                ocr = {"exe": exe, "lang": self.app.lang_var.get() or "eng"}
            info = X.redact_pdf(self.path, dst, self.boxes, int(self.dpi.get()), self.strip.get(), ocr, None, overwrite)
            self.log.write("OK  %s" % dst)
            self.log.write("%d area(s) on %d page(s) blacked out%s" % (info["areas"], info["pages_redacted"],
                           " (pages kept searchable)" if info["ocr"] else ""))
            self.log.write("Open the new file and check every redaction before you share it.")
        except Exception as e:
            messagebox.showwarning("Redact", str(e))


# --------------------------------------------------------------------------
# Tab 7: OCR_Scan
# --------------------------------------------------------------------------
class OcrTab(ttk.Frame):
    """Scanned PDF or pictures -> searchable PDF and/or text file (uses the free Tesseract)."""

    def __init__(self, master, app):
        super().__init__(master)
        self.app, self.files = app, []
        left = ttk.Frame(self)
        left.pack(side="left", fill="both", expand=True, padx=8, pady=8)
        right = ttk.Frame(self)
        right.pack(side="left", fill="y", padx=8, pady=8)

        fr = ttk.LabelFrame(left, text="1. Scanned PDFs or pictures (JPG, PNG, TIFF, BMP)")
        fr.pack(fill="both", expand=True)
        self.lb = tk.Listbox(fr, height=10, selectmode="extended")
        self.lb.pack(fill="both", expand=True, padx=6, pady=6)
        bt = ttk.Frame(fr)
        bt.pack(fill="x", padx=6, pady=(0, 6))
        ttk.Button(bt, text="Add files...", command=self.add).pack(side="left")
        ttk.Button(bt, text="Remove selected", command=self.remove).pack(side="left", padx=4)
        ttk.Button(bt, text="Clear", command=self.clear).pack(side="left")
        self.progress = ttk.Label(left, text="", foreground="#003366")
        self.progress.pack(anchor="w", pady=(8, 2))
        self.log = LogBox(left, height=8)
        self.log.pack(fill="both", expand=True)

        ft = ttk.LabelFrame(right, text="2. Tesseract (free OCR program)")
        ft.pack(fill="x")
        r = ttk.Frame(ft)
        r.pack(anchor="w", padx=6, pady=(6, 2))
        ttk.Entry(r, textvariable=app.tess_var, width=34).pack(side="left")
        ttk.Button(r, text="Browse...", command=self.browse_tess).pack(side="left", padx=4)
        ttk.Button(ft, text="Check Tesseract", command=self.check).pack(anchor="w", padx=6, pady=2)
        self.status = ttk.Label(ft, text="Not checked yet.", wraplength=340, foreground="#666")
        self.status.pack(anchor="w", padx=6, pady=(0, 6))
        fo = ttk.LabelFrame(right, text="3. Options")
        fo.pack(fill="x", pady=8)
        self.dpi = tk.StringVar(value="300")
        self.make_pdf, self.make_txt, self.skip = tk.BooleanVar(value=True), tk.BooleanVar(value=False), tk.BooleanVar(value=True)
        g = ttk.Frame(fo)
        g.pack(anchor="w", padx=6, pady=(6, 2))
        ttk.Label(g, text="Language").grid(row=0, column=0, sticky="e", padx=(0, 6))
        self.lang_cb = ttk.Combobox(g, textvariable=app.lang_var, values=["eng"], width=14)
        self.lang_cb.grid(row=0, column=1, sticky="w")
        ttk.Label(g, text="Scan quality (dpi)").grid(row=1, column=0, sticky="e", padx=(0, 6), pady=3)
        ttk.Combobox(g, textvariable=self.dpi, values=["200", "300", "400"], state="readonly", width=6).grid(row=1, column=1, sticky="w")
        ttk.Checkbutton(fo, text="Create searchable PDF", variable=self.make_pdf).pack(anchor="w", padx=6)
        ttk.Checkbutton(fo, text="Also create text file (.txt)", variable=self.make_txt).pack(anchor="w", padx=6)
        ttk.Checkbutton(fo, text="Skip pages that already contain text", variable=self.skip).pack(anchor="w", padx=6, pady=(0, 6))
        fs = ttk.LabelFrame(right, text="4. Save location")
        fs.pack(fill="x")
        self.out_dir, self.suffix = tk.StringVar(), tk.StringVar(value="_ocr")
        ttk.Entry(fs, textvariable=self.out_dir, width=30).grid(row=0, column=0, padx=6, pady=4)
        ttk.Button(fs, text="Browse...", command=lambda: self.out_dir.set(filedialog.askdirectory() or self.out_dir.get())).grid(row=0, column=1)
        ttk.Label(fs, text="Blank folder = same folder as the original", foreground="#666").grid(row=1, column=0, columnspan=2, sticky="w", padx=6)
        ttk.Label(fs, text="Name suffix").grid(row=2, column=0, sticky="e", padx=6, pady=4)
        ttk.Entry(fs, textvariable=self.suffix, width=12).grid(row=2, column=1, sticky="w")
        self.security = SecurityFrame(right)
        self.security.pack(fill="x", pady=8)
        ttk.Button(right, text="Start OCR", command=self.run).pack(pady=4, ipadx=16, ipady=4)

    def add(self):
        for p in filedialog.askopenfilenames(title="Select scanned PDFs or pictures",
                                             filetypes=[("PDF and pictures", "*.pdf *.png *.jpg *.jpeg *.tif *.tiff *.bmp")]):
            if p not in self.files:
                self.files.append(p)
                self.lb.insert("end", p)

    def remove(self):
        for i in reversed(self.lb.curselection()):
            self.lb.delete(i)
            del self.files[i]

    def clear(self):
        self.lb.delete(0, "end")
        self.files = []

    def browse_tess(self):
        p = filedialog.askopenfilename(title="Find tesseract.exe", filetypes=[("Tesseract", "tesseract.exe"), ("All files", "*.*")])
        if p:
            self.app.tess_var.set(p)
            self.check()

    def check(self):
        exe = X.find_tesseract(self.app.tess_var.get())
        if not exe:
            self.status.configure(text="Tesseract was not found. Install it (see the user manual, section OCR_Scan), then press Check again, or use Browse to find tesseract.exe.")
            return None
        try:
            ver, langs = X.tesseract_info(exe)
        except RuntimeError as e:
            self.status.configure(text=str(e))
            return None
        self.app.tess_var.set(exe)
        self.lang_cb.configure(values=langs)
        if self.app.lang_var.get().split("+")[0] not in langs:
            self.app.lang_var.set(langs[0])
        self.status.configure(text="OK: %s.  Languages installed: %s" % (ver, ", ".join(langs)))
        X.save_settings({"tesseract": exe, "lang": self.app.lang_var.get()})
        return exe

    def run(self):
        try:
            if not self.files:
                raise ValueError("Add at least one file.")
            exe = self.check()
            if not exe:
                raise ValueError("Tesseract is needed for OCR. See the message under 'Check Tesseract'.")
            lang = self.app.lang_var.get().strip() or "eng"
            X.save_settings({"tesseract": exe, "lang": lang})
            done = 0
            for src in self.files:
                out_dir = self.out_dir.get().strip() or os.path.dirname(src)
                dst = os.path.join(out_dir, os.path.splitext(os.path.basename(src))[0] + self.suffix.get() + ".pdf")
                paths = [dst] if self.make_pdf.get() else [os.path.splitext(dst)[0] + ".txt"]
                if self.make_pdf.get() and self.make_txt.get():
                    paths.append(os.path.splitext(dst)[0] + ".txt")
                overwrite = False
                if any(os.path.exists(p) for p in paths):
                    if not messagebox.askyesno("File exists", "Overwrite?\n" + "\n".join(paths)):
                        self.log.write("Skipped: " + os.path.basename(src))
                        continue
                    overwrite = True
                name = os.path.basename(src)

                def prog(i, n, name=name):
                    self.progress.configure(text="%s: page %d of %d" % (name, min(i + 1, n), n))
                    self.progress.update_idletasks()

                try:
                    info = X.ocr_file(exe, src, dst, lang, int(self.dpi.get()), self.make_pdf.get(), self.make_txt.get(),
                                      self.skip.get(), self.security.get(), overwrite, prog)
                    outs = ", ".join(os.path.basename(p) for p in (info["pdf"], info["txt"]) if p)
                    msg = "OK  %s  (%d pages, %d read by OCR)" % (outs, info["pages"], info["ocr_pages"])
                    if info["owner_password"]:
                        msg += "  owner password: " + info["owner_password"]
                    self.log.write(msg)
                    done += 1
                except Exception as e:
                    self.log.write("FAILED  %s : %s" % (name, e))
            self.progress.configure(text="")
            self.log.write("Finished: %d of %d file(s)." % (done, len(self.files)))
        except Exception as e:
            messagebox.showwarning("OCR_Scan", str(e))


# --------------------------------------------------------------------------
# Tab 8: About
# --------------------------------------------------------------------------
class AboutTab(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master)
        left = ttk.Frame(self)
        left.pack(side="left", anchor="n", padx=28, pady=22)
        self._photo = load_photo(280)
        if self._photo:
            tk.Label(left, image=self._photo).pack()
        right = ttk.Frame(self)
        right.pack(side="left", fill="both", expand=True, padx=10, pady=22)
        tk.Label(right, text="e-Stamp", font=("Segoe UI", 28, "bold"), fg="#1F4E79").pack(anchor="w")
        ttk.Label(right, text="GMP document stamping and sequence numbering").pack(anchor="w")
        tk.Label(right, text=CAPTION, font=("Segoe UI", 11, "italic"), fg="#1F2D3D").pack(anchor="w", pady=(12, 12))
        grid = ttk.Frame(right)
        grid.pack(anchor="w")
        for r, (k, v) in enumerate((("Version", eng.APP_VERSION), ("Python", platform.python_version()),
                                    ("Stamps folder", eng.STAMP_DIR),
                                    ("Error log", os.path.join(eng.APP_DIR, "estamp_error.log")),
                                    ("Licence", "MIT"))):
            ttk.Label(grid, text=k + ":", foreground="#55606c").grid(row=r, column=0, sticky="ne", padx=(0, 8), pady=1)
            ttk.Label(grid, text=v, wraplength=520, justify="left").grid(row=r, column=1, sticky="w", pady=1)
        tk.Label(right, justify="left", anchor="w", wraplength=560, text=(
            "What you can do\n"
            "  - Design and save stamps, or import a scan of your physical stamp\n"
            "  - Stamp one or many PDFs: all pages, fixed or free position, any size\n"
            "  - Number workbook copies (0001/26 ...) one by one or in batches,\n"
            "    each workbook with its own numbers\n"
            "  - Merge PDFs and remove or keep pages (odd, even, ranges)\n"
            "  - Black out confidential areas or words for good (redaction)\n"
            "  - Read scanned pages with OCR into searchable PDFs or text files\n"
            "  - Printable or non-printable output. Original files are never changed.")).pack(anchor="w", pady=14)
        bt = ttk.Frame(right)
        bt.pack(anchor="w")
        ttk.Button(bt, text="Open user manual (PDF)", command=lambda: open_path(MANUAL)).pack(side="left", padx=(0, 8))
        ttk.Button(bt, text="Open stamps folder", command=lambda: open_path(eng.STAMP_DIR)).pack(side="left")


# --------------------------------------------------------------------------
# Main window, splash and footer banner
# --------------------------------------------------------------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1020x700")
        self.minsize(960, 640)
        eng.ensure_default_stamps()
        cfg = X.load_settings()
        self.tess_var = tk.StringVar(value=X.find_tesseract(cfg.get("tesseract", "")))
        self.lang_var = tk.StringVar(value=cfg.get("lang", "eng"))

        banner = tk.Frame(self, bg="#EEF2F7", highlightthickness=1, highlightbackground="#C8D0DA")
        banner.pack(side="bottom", fill="x")
        self._small = load_photo(38)
        if self._small:
            tk.Label(banner, image=self._small, bg="#EEF2F7").pack(side="left", padx=8, pady=3)
        tk.Label(banner, text=CAPTION, bg="#EEF2F7", fg="#1F2D3D", font=("Segoe UI", 9, "italic")).pack(side="left")

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=6, pady=6)
        self.designer = DesignerTab(nb, self)
        self.doc = DocTab(nb, self)
        self.seq = SeqTab(nb, self)
        self.batch = BatchTab(nb, self)
        self.merge = MergeTab(nb, self)
        self.redact = RedactTab(nb, self)
        self.ocr = OcrTab(nb, self)
        self.about = AboutTab(nb, self)
        nb.add(self.designer, text="  Stamp_Designer  ")
        nb.add(self.doc, text="  Stamp_Doc  ")
        nb.add(self.seq, text="  Sequences  ")
        nb.add(self.batch, text="  Batch Sequences  ")
        nb.add(self.merge, text="  Merge_Edit  ")
        nb.add(self.redact, text="  Redact  ")
        nb.add(self.ocr, text="  OCR_Scan  ")
        nb.add(self.about, text="  About  ")

    def stamps_changed(self):
        self.doc.refresh_stamps()

    def report_callback_exception(self, exc, val, tb):
        """Show errors in a box and save them (a windowed .exe has no console to print to)."""
        log_error("".join(traceback.format_exception(exc, val, tb)))
        try:
            messagebox.showerror("e-Stamp error", "%s\n\nDetails were saved in estamp_error.log" % val)
        except Exception:
            pass


def show_splash(root, on_done, ms=3000):
    sp = tk.Toplevel(root)
    sp.overrideredirect(True)
    sp.configure(bg="white", highlightthickness=2, highlightbackground="#1F4E79")
    tk.Label(sp, text="e-Stamp", font=("Segoe UI", 22, "bold"), bg="white", fg="#1F4E79").pack(pady=(14, 2))
    tk.Label(sp, text="GMP document stamping and sequence numbering", bg="white", fg="#555").pack()
    sp._photo = load_photo(250)
    if sp._photo:
        tk.Label(sp, image=sp._photo, bg="white").pack(padx=30, pady=10)
    tk.Label(sp, text=CAPTION, bg="white", fg="#1F2D3D", font=("Segoe UI", 10, "italic"), wraplength=360, justify="center").pack(padx=20, pady=(0, 16))
    sp.update_idletasks()
    x = (sp.winfo_screenwidth() - sp.winfo_reqwidth()) // 2
    y = (sp.winfo_screenheight() - sp.winfo_reqheight()) // 2
    sp.geometry("+%d+%d" % (x, y))
    sp.after(ms, lambda: (sp.destroy(), on_done()))


def main():
    try:
        app = App()
        app.withdraw()
        show_splash(app, app.deiconify)
        app.mainloop()
    except Exception:
        log_error(traceback.format_exc())
        raise


if __name__ == "__main__":
    main()
