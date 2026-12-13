"""
e-Stamp extras: REDACTION and OCR (no GUI code).

Needs  pypdfium2  (free; draws PDF pages)  and, for OCR, the free Tesseract program
(https://github.com/UB-Mannheim/tesseract/wiki).  Python 3.8+.

Redaction really removes the content: every redacted page is redrawn as a picture with
solid black boxes burned into it, so the hidden text cannot be copied or recovered.
"""
import io
import os
import re
import json
import shutil
import tempfile
import subprocess

from PIL import Image, ImageDraw
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.lib.utils import ImageReader
from pypdf import PdfReader, PdfWriter

import estamp_engine as eng

try:
    import pypdfium2 as pdfium
except Exception:  # not installed
    pdfium = None

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp")
SETTINGS_FILE = os.path.join(eng.APP_DIR, "settings.json")


# --------------------------------------------------------------------------
# Settings (remembers where Tesseract is)
# --------------------------------------------------------------------------
def load_settings():
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def save_settings(d):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as fh:
            json.dump(d, fh, indent=2)
    except Exception:
        pass


# --------------------------------------------------------------------------
# Page rendering (pdfium)
# --------------------------------------------------------------------------
def have_renderer():
    return pdfium is not None


def open_pdfium(path):
    if pdfium is None:
        raise RuntimeError("The page renderer (pypdfium2) is not installed.\nRun:  pip install pypdfium2")
    try:
        return pdfium.PdfDocument(path)
    except Exception as e:
        raise ValueError("Cannot open %s: %s" % (os.path.basename(path), e))


def _close(obj):
    try:
        obj.close()
    except Exception:
        pass


def render_page(doc, i, scale):
    page = doc[i]
    try:
        return page.render(scale=scale).to_pil().convert("RGB")
    finally:
        _close(page)


def page_size(doc, i):
    page = doc[i]
    try:
        return page.get_size()
    finally:
        _close(page)


def render_preview(doc, i, box_w, box_h):
    """Page image that fits inside box_w x box_h pixels (for the screen)."""
    pw, ph = page_size(doc, i)
    return render_page(doc, i, min(box_w / pw, box_h / ph))


# --------------------------------------------------------------------------
# Finding text to redact
# --------------------------------------------------------------------------
def _line_rects(boxes):
    rects = []
    for (l, b, r, t) in boxes:
        if r - l <= 0.01 or t - b <= 0.01:
            continue
        if rects:
            L, B, R, T = rects[-1]
            overlap = min(T, t) - max(B, b)
            if overlap >= 0.5 * min(T - B, t - b):
                rects[-1] = (min(L, l), min(B, b), max(R, r), max(T, t))
                continue
        rects.append((l, b, r, t))
    return rects


def find_text_boxes(doc, text, match_case=False, pad=1.5):
    """All places where `text` occurs -> {page_index: [(fx0, fy0, fx1, fy1), ...]}
    as fractions of the displayed page, measured from the top-left corner."""
    out = {}
    text = text.strip()
    if not text:
        return out
    for i in range(len(doc)):
        page = doc[i]
        try:
            pw, ph = page.get_size()
            rot = page.get_rotation() % 360
            try:
                cl, cb, _, _ = page.get_cropbox()
            except Exception:
                cl, cb = 0.0, 0.0
            W, H = (ph, pw) if rot in (90, 270) else (pw, ph)  # unrotated size
            tp = page.get_textpage()
            searcher = tp.search(text, match_case=match_case)
            while True:
                m = searcher.get_next()
                if not m:
                    break
                idx, cnt = m
                for (l, b, r, t) in _line_rects([tp.get_charbox(k) for k in range(idx, idx + cnt)]):
                    l, r, b, t = l - cl - pad, r - cl + pad, b - cb - pad, t - cb + pad
                    pts = []
                    for (x, y) in ((l, b), (r, t)):
                        if rot == 0:
                            pts.append((x, H - y))
                        elif rot == 90:
                            pts.append((y, x))
                        elif rot == 180:
                            pts.append((W - x, y))
                        else:
                            pts.append((H - y, W - x))
                    x0, x1 = sorted((pts[0][0], pts[1][0]))
                    y0, y1 = sorted((pts[0][1], pts[1][1]))
                    out.setdefault(i, []).append((max(0.0, x0 / pw), max(0.0, y0 / ph),
                                                  min(1.0, x1 / pw), min(1.0, y1 / ph)))
        finally:
            _close(page)
    return out


# --------------------------------------------------------------------------
# Tesseract (OCR engine)
# --------------------------------------------------------------------------
def _run(cmd, timeout=900):
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def find_tesseract(custom=""):
    """Path of tesseract(.exe) or '' if it cannot be found."""
    cands = [custom, os.path.join(eng.APP_DIR, "tesseract", "tesseract.exe"), shutil.which("tesseract")]
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"),
                 r"C:\Program Files", r"C:\Program Files (x86)"):
        if base:
            cands.append(os.path.join(base, "Tesseract-OCR", "tesseract.exe"))
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return ""


def tesseract_info(exe):
    """(version_text, [languages]) - raises RuntimeError if Tesseract does not run."""
    try:
        v = _run([exe, "--version"], 60)
        ver = (v.stdout or v.stderr).decode(errors="replace").splitlines()[0].strip()
        l = _run([exe, "--list-langs"], 60)
        langs = [x.strip() for x in l.stdout.decode(errors="replace").splitlines()[1:]
                 if x.strip() and x.strip() != "osd"]
    except Exception as e:
        raise RuntimeError("Tesseract could not be started: %s" % e)
    return ver, langs or ["eng"]


def tesseract_page(exe, img_path, lang="eng", want_text=False):
    """OCR one image file -> (one-page searchable PDF bytes, text)."""
    base = os.path.splitext(img_path)[0] + "_ocr"
    cmd = [exe, img_path, base, "-l", lang, "pdf"] + (["txt"] if want_text else [])
    r = _run(cmd)
    if r.returncode != 0 or not os.path.exists(base + ".pdf"):
        raise RuntimeError("Tesseract failed: " + r.stderr.decode(errors="replace")[-300:])
    with open(base + ".pdf", "rb") as fh:
        pdf = fh.read()
    text = ""
    if want_text and os.path.exists(base + ".txt"):
        with open(base + ".txt", "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    return pdf, text


# --------------------------------------------------------------------------
# Redaction
# --------------------------------------------------------------------------
def _picture_page_pdf(img, pw, ph):
    """One-page PDF of exactly pw x ph points containing the picture."""
    jb = io.BytesIO()
    img.save(jb, "JPEG", quality=88)
    jb.seek(0)
    buf = io.BytesIO()
    c = rl_canvas.Canvas(buf, pagesize=(pw, ph))
    c.drawImage(ImageReader(jb), 0, 0, pw, ph)
    c.showPage()
    c.save()
    return buf.getvalue()


def redact_pdf(src, dst, boxes, dpi=200, strip_metadata=True, ocr=None,
               security=None, overwrite=False):
    """Black out areas for good.
    boxes : {page_index (0-based): [(fx0, fy0, fx1, fy1), ...]} fractions of the page, top-left origin
    ocr   : None, or {'exe': tesseract path, 'lang': 'eng'} to keep redacted pages searchable
            (the black boxes are drawn first, so the hidden words are not in the new text layer)
    Redacted pages become pictures; other pages are copied unchanged. The original is untouched."""
    eng._check_paths(src, dst, overwrite)
    boxes = {int(k): v for k, v in boxes.items() if v}
    if not boxes:
        raise ValueError("Mark at least one area or word to redact first.")
    reader = eng._open_reader(src)
    n = len(reader.pages)
    if min(boxes) < 0 or max(boxes) >= n:
        raise ValueError("A redaction is on a page that does not exist.")
    doc = open_pdfium(src)
    tmp = tempfile.mkdtemp(prefix="estamp_")
    new_pages = {}
    try:
        for k in sorted(boxes):
            pw, ph = page_size(doc, k)
            img = render_page(doc, k, dpi / 72.0)
            d = ImageDraw.Draw(img)
            for (fx0, fy0, fx1, fy1) in boxes[k]:
                d.rectangle([int(fx0 * img.width), int(fy0 * img.height),
                             int(fx1 * img.width) + 1, int(fy1 * img.height) + 1], fill=(0, 0, 0))
            if ocr:
                jp = os.path.join(tmp, "p%d.jpg" % k)
                img.save(jp, "JPEG", quality=88, dpi=(dpi, dpi))
                new_pages[k], _ = tesseract_page(ocr["exe"], jp, ocr.get("lang", "eng"))
            else:
                new_pages[k] = _picture_page_pdf(img, pw, ph)
    finally:
        _close(doc)
        shutil.rmtree(tmp, ignore_errors=True)
    writer = PdfWriter()
    for i, page in enumerate(reader.pages):
        if i in new_pages:
            writer.add_page(PdfReader(io.BytesIO(new_pages[i])).pages[0])
        else:
            writer.add_page(page)
    if not strip_metadata and reader.metadata:
        try:
            writer.add_metadata({k: str(v) for k, v in reader.metadata.items()})
        except Exception:
            pass
    owner = eng._write(writer, dst, security)
    return {"pages_redacted": len(new_pages), "areas": sum(len(v) for v in boxes.values()),
            "ocr": bool(ocr), "owner_password": owner}


# --------------------------------------------------------------------------
# OCR scanner  (scanned PDF / pictures -> searchable PDF and/or text file)
# --------------------------------------------------------------------------
def _frames(path):
    """Pictures of an image file (every page of a multi-page TIFF)."""
    im = Image.open(path)
    dpi = im.info.get("dpi") or (300, 300)
    n = getattr(im, "n_frames", 1)
    for k in range(n):
        im.seek(k)
        yield im.convert("RGB"), (int(round(dpi[0])) or 300, int(round(dpi[1])) or 300)


def ocr_file(exe, src, dst, lang="eng", dpi=300, make_pdf=True, make_txt=False,
             skip_text_pages=True, security=None, overwrite=False, progress=None):
    """OCR a scanned PDF or a picture. Writes dst (searchable PDF) and/or dst's .txt twin."""
    if not (make_pdf or make_txt):
        raise ValueError("Choose at least one output (searchable PDF or text file).")
    if not exe:
        raise RuntimeError("Tesseract was not found. Install it, then press 'Check Tesseract'.")
    txt_path = os.path.splitext(dst)[0] + ".txt"
    eng._check_paths(src, dst, overwrite)
    if make_txt and not make_pdf and os.path.exists(txt_path) and not overwrite:
        raise FileExistsError(txt_path)
    tmp = tempfile.mkdtemp(prefix="estamp_")
    pdf_pages, texts, ocr_done = [], [], 0
    try:
        if src.lower().endswith(".pdf"):
            reader = eng._open_reader(src)
            doc = open_pdfium(src)
            total = len(reader.pages)
            try:
                for i in range(total):
                    if progress:
                        progress(i, total)
                    has_text = False
                    if skip_text_pages:
                        pg = doc[i]
                        try:
                            has_text = pg.get_textpage().count_chars() >= 20
                        finally:
                            _close(pg)
                    if has_text:
                        pdf_pages.append(reader.pages[i])
                        texts.append(reader.pages[i].extract_text() or "")
                        continue
                    img = render_page(doc, i, dpi / 72.0)
                    jp = os.path.join(tmp, "p%d.jpg" % i)
                    img.save(jp, "JPEG", quality=85, dpi=(dpi, dpi))
                    data, txt = tesseract_page(exe, jp, lang, make_txt)
                    pdf_pages.append(PdfReader(io.BytesIO(data)).pages[0])
                    texts.append(txt)
                    ocr_done += 1
            finally:
                _close(doc)
        else:
            frames = list(_frames(src))
            total = len(frames)
            for i, (img, dp) in enumerate(frames):
                if progress:
                    progress(i, total)
                jp = os.path.join(tmp, "p%d.jpg" % i)
                img.save(jp, "JPEG", quality=88, dpi=dp)
                data, txt = tesseract_page(exe, jp, lang, make_txt)
                pdf_pages.append(PdfReader(io.BytesIO(data)).pages[0])
                texts.append(txt)
                ocr_done += 1
        if progress:
            progress(total, total)
        owner = None
        if make_pdf:
            writer = PdfWriter()
            for p in pdf_pages:
                writer.add_page(p)
            owner = eng._write(writer, dst, security)
        if make_txt:
            with open(txt_path, "w", encoding="utf-8") as fh:
                fh.write("\n\n".join("----- Page %d -----\n%s" % (i + 1, t.strip()) for i, t in enumerate(texts)))
        return {"pages": total, "ocr_pages": ocr_done, "pdf": dst if make_pdf else "",
                "txt": txt_path if make_txt else "", "owner_password": owner}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
