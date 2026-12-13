"""Quick check of the engine without any GUI:  python selftest.py"""
import os, tempfile
from reportlab.pdfgen import canvas
import estamp_engine as eng
from pypdf import PdfReader, PdfWriter

tmp = tempfile.mkdtemp()
src = os.path.join(tmp, "workbook.pdf")
c = canvas.Canvas(src)
for i in range(3):
    c.setFont("Helvetica", 20); c.drawString(100, 700, "Workbook page %d" % (i + 1)); c.showPage()
c.save()
# make page 2 rotated, to prove stamps land correctly on rotated pages
w = PdfWriter(); r = PdfReader(src)
for i, p in enumerate(r.pages):
    if i == 1: p.rotate(90)
    w.add_page(p)
w.write(open(src, "wb"))

eng.ensure_default_stamps()
st = eng.load_stamp("Master Copy")
out1 = os.path.join(tmp, "stamped.pdf")
print(eng.stamp_pdf(src, out1, st, {"mode": "fixed", "anchor": "top-right", "margin_mm": 10},
                    extra_lines=eng.build_extra_lines(True, "%d-%m-%Y", True, "QC")))
cfg = dict(start=1, sets=4, prefix="", digits=4, suffix="/26", anchor="bottom-center",
           margin_mm=10, font="Helvetica-Bold", size=12, color="#000000")
out2 = os.path.join(tmp, "seq.pdf")
print(eng.sequence_pdf(out1, out2, cfg))
out3 = os.path.join(tmp, "secure.pdf")
print(eng.stamp_pdf(src, out3, eng.load_stamp("Controlled Copy"), {"mode": "free", "fx": .5, "fy": .5},
                    security={"mode": "non_printable"}))
print("pages in seq output:", len(PdfReader(out2).pages), "| secure encrypted:", PdfReader(out3).is_encrypted)
try:
    eng.stamp_pdf(src, src, st, {"mode": "fixed", "anchor": "top-left"}, overwrite=True)
except ValueError as e:
    print("original protected:", e)
print(tmp)

# --- redaction check (needs pypdfium2) -------------------------------------
try:
    import estamp_extra as X
    if X.have_renderer():
        doc = X.open_pdfium(src)
        hits = X.find_text_boxes(doc, "Workbook page 1")
        out4 = os.path.join(tmp, "redacted.pdf")
        X.redact_pdf(src, out4, hits)
        txt = PdfReader(out4).pages[0].extract_text() or ""
        print("redaction: word removed from page 1 ->", "Workbook" not in txt,
              "| other pages keep text ->", "Workbook" in (PdfReader(out4).pages[2].extract_text() or ""))
    else:
        print("redaction: skipped (pip install pypdfium2)")
    exe = X.find_tesseract()
    print("OCR: Tesseract", "found at " + exe if exe else "not installed (only needed for OCR_Scan)")
except Exception as e:
    print("redaction/OCR check failed:", e)
