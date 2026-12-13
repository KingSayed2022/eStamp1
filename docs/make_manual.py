"""Builds e-Stamp_User_Manual.pdf  (run:  python docs/make_manual.py)  - needs only reportlab."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import estamp_engine as eng
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table,
                                TableStyle, PageBreak, Image, KeepTogether, NextPageTemplate)
from reportlab.platypus.tableofcontents import TableOfContents

OUT = os.path.join(HERE, "e-Stamp_User_Manual.pdf")
PHOTO = os.path.join(os.path.dirname(HERE), "assets", "developer.png")
CAP = "Developed by Sayed Mahaboob Subhani- Senior Pharmaceutical professional"
BLUE, GREY = colors.HexColor("#1F4E79"), colors.HexColor("#55606c")

ss = getSampleStyleSheet()
def st(name, **kw):
    return ParagraphStyle(name, parent=ss["Normal"], **kw)
BODY = st("B", fontName="Helvetica", fontSize=10, leading=14.5, spaceAfter=5)
H1 = st("H1", fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=BLUE, spaceBefore=6, spaceAfter=8, keepWithNext=1)
H2 = st("H2", fontName="Helvetica-Bold", fontSize=12, leading=15, textColor=BLUE, spaceBefore=9, spaceAfter=4, keepWithNext=1)
CELL = st("C", fontName="Helvetica", fontSize=9, leading=12)
CELLB = st("CB", fontName="Helvetica-Bold", fontSize=9, leading=12, textColor=colors.white)
NOTE = st("N", fontName="Helvetica", fontSize=9.5, leading=13.5, leftIndent=8, rightIndent=8, textColor=colors.HexColor("#3a4654"))
CODE = st("K", fontName="Courier", fontSize=9.5, leading=13)
TOC1 = st("T1", fontName="Helvetica", fontSize=11, leading=18, leftIndent=6)

story = []
def h1(t): story.append(Paragraph(t, H1))
def h2(t): story.append(Paragraph(t, H2))
def p(t): story.append(Paragraph(t, BODY))
def bullets(items):
    for t in items:
        story.append(Paragraph(t, BODY, bulletText="\u2022"))
def steps(items):
    for i, t in enumerate(items, 1):
        story.append(Paragraph(t, BODY, bulletText="%d." % i))
def note(t, title="Note"):
    box = Table([[Paragraph("<b>%s:</b> %s" % (title, t), NOTE)]], colWidths=[170 * mm])
    box.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#EEF2F7")),
                             ("LINEBEFORE", (0, 0), (0, -1), 3, BLUE), ("TOPPADDING", (0, 0), (-1, -1), 6),
                             ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    story.extend([box, Spacer(1, 7)])
def table(rows, widths, header=True):
    data = [[Paragraph(str(c), CELLB if (header and r == 0) else CELL) for c in row] for r, row in enumerate(rows)]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1 if header else 0)
    sty = [("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#b6c0cc")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    if header:
        sty.append(("BACKGROUND", (0, 0), (-1, 0), BLUE))
    t.setStyle(TableStyle(sty))
    story.extend([t, Spacer(1, 8)])

# ---------------------------------------------------------------- cover
story.append(Spacer(1, 38 * mm))
story.append(Paragraph("e-Stamp", st("T", fontName="Helvetica-Bold", fontSize=44, leading=50, textColor=BLUE, alignment=TA_CENTER)))
story.append(Paragraph("User Manual", st("S", fontName="Helvetica", fontSize=24, leading=30, alignment=TA_CENTER)))
story.append(Spacer(1, 6 * mm))
story.append(Paragraph("GMP document stamping, sequence numbering,<br/>merging and page editing for PDF files",
                       st("S2", fontName="Helvetica", fontSize=13, leading=18, alignment=TA_CENTER, textColor=GREY)))
story.append(Spacer(1, 16 * mm))
if os.path.exists(PHOTO):
    img = Image(PHOTO, width=38 * mm, height=38 * mm * 531 / 413.0)
    img.hAlign = "CENTER"
    story.append(img)
story.append(Spacer(1, 6 * mm))
story.append(Paragraph("<i>%s</i>" % CAP, st("CC", fontName="Helvetica", fontSize=11, leading=15, alignment=TA_CENTER)))
story.append(Spacer(1, 22 * mm))
story.append(Paragraph("Version %s  |  December 2026" % eng.APP_VERSION, st("V", fontName="Helvetica", fontSize=10, alignment=TA_CENTER, textColor=GREY)))
story.append(NextPageTemplate("main"))
story.append(PageBreak())

story.append(Paragraph("Contents", ParagraphStyle("H1x", parent=H1)))
toc = TableOfContents()
toc.levelStyles = [TOC1]
story.append(toc)
story.append(PageBreak())

# ---------------------------------------------------------------- 1
h1("1. What is e-Stamp?")
p("e-Stamp is a Windows desktop program for pharmaceutical and other GMP-regulated companies. It puts the stamps "
  "that every distributed document must carry (for example <b>Controlled Copy</b>, <b>Uncontrolled Copy</b>, "
  "<b>Master Copy</b>, <b>Authorized Copy</b>) onto PDF files, numbers workbook copies in sequence, and merges or trims PDFs.")
bullets(["<b>Stamp_Designer</b> - design stamps, or import a scan of your own physical (rubber) stamp.",
         "<b>Stamp_Doc</b> - stamp one or many PDFs, every page, at a fixed or free position and any size.",
         "<b>Sequences</b> - make N numbered copies of a workbook (0001/26, 0002/26 ...) in one PDF.",
         "<b>Batch Sequences</b> - the same for many workbooks, each with its own number range.",
         "<b>Merge_Edit</b> - merge PDFs; remove or keep chosen, odd or even pages.",
         "<b>Redact</b> - black out confidential areas or words permanently.",
         "<b>OCR_Scan</b> - turn scanned pages into searchable PDFs or text files.",
         "<b>About</b> - version, developer, and shortcuts to this manual and the stamps folder."])
note("Your original PDF files are never changed. Every result is saved as a new file in the folder you choose.", "Important")

# ---------------------------------------------------------------- 2
h1("2. Installing")
h2("Option A - ready-made program (recommended)")
steps(["Download the <b>e-Stamp-windows</b> package and extract it to a normal folder such as <b>D:\\e-Stamp</b>. "
       "Do not use <i>Program Files</i>, because e-Stamp saves your stamps next to the program.",
       "Open the folder and double-click <b>e-Stamp.exe</b>."])
h2("Option B - run from the Python source")
steps(["Install <b>Python 3.8.x</b> from python.org (the last version that runs on Windows 7). Tick <i>Add Python to PATH</i> and keep <i>tcl/tk</i> selected.",
       "Open Command Prompt in the e-Stamp folder and run:  <font name='Courier'>pip install -r requirements.txt</font>",
       "Optional check:  <font name='Courier'>python selftest.py</font>",
       "Start the program with <b>run_estamp.bat</b>."])
h2("OCR needs one more free program")
p("The <b>OCR_Scan</b> tab (and the option to keep redacted pages searchable) uses <b>Tesseract</b>. See section 10 for how to install it. "
  "Everything else works without it.")
note("Windows 7 needs Service Pack 1 and the <i>Universal C Runtime</i> update (KB2999226) before Python 3.8 or the .exe will start. "
     "Windows 8, 10 and 11 need nothing extra. Windows 7 no longer receives security updates from Microsoft.", "Windows 7")

# ---------------------------------------------------------------- 3
h1("3. The screen")
p("When e-Stamp starts, a splash screen shows the developer name for a few seconds. The main window then has eight tabs. "
  "A small banner with the developer photo and name stays at the bottom of every tab.")
table([["Tab", "Use it to"],
       ["Stamp_Designer", "Create, edit, save and delete stamps; import a scanned physical stamp."],
       ["Stamp_Doc", "Apply a saved stamp to the pages of one or many PDFs."],
       ["Sequences", "Make numbered sets of one PDF and join them into one PDF."],
       ["Batch Sequences", "Numbered sets for many PDFs, each with its own numbers."],
       ["Merge_Edit", "Join PDFs in a chosen order; remove or keep pages."],
       ["Redact", "Black out areas or words for good before sharing a PDF."],
       ["OCR_Scan", "Read scanned pages and make searchable PDFs / text files."],
       ["About", "Version, developer, open this manual or the stamps folder."]], [40, 130])

# ---------------------------------------------------------------- 4
h1("4. Stamp_Designer")
p("The left list shows saved stamps. The middle shows the settings of the selected stamp. The right shows a live preview "
  "(the angle is applied when stamping but not shown in the preview). Four starter stamps are created the first time you run e-Stamp.")
h2("Create a stamp")
steps(["Press <b>New stamp</b> and type a <b>Stamp name</b>.",
       "Choose the <b>Shape</b>: circle, double circle, ellipse, double ellipse, rectangle, double rectangle, rounded rectangle, double rounded rectangle, or text only.",
       "Type the <b>Text</b>, one line per row (for example CONTROLLED on row 1 and COPY on row 2).",
       "Choose <b>Font</b>, <b>Font size</b>, <b>Colour</b>, <b>Line width</b>, <b>Width</b> and <b>Height</b> in mm, and an <b>Angle</b> if you want it tilted.",
       "Press <b>Save stamp</b>. It is now available in Stamp_Doc."])
note("Text that is too long shrinks automatically to fit inside the border. A circle uses the smaller of width and height.")
h2("Import a scan of your physical stamp")
p("Many companies already own a rubber stamp. Stamp it on plain white paper, scan it, and let e-Stamp turn the paper transparent.")
steps(["Stamp firmly on plain white paper. Scan in colour at about 300 dpi (a phone photo in good light also works).",
       "Press <b>Import scanned stamp...</b> and choose the scan (JPG, PNG, TIFF or BMP).",
       "Move <b>Threshold</b> until the white paper disappears but all the ink stays (it starts at an automatic guess). "
       "Raise it to keep faint ink; lower it to remove grey shading.",
       "Use <b>Edge softness</b>, <b>Trim scanner edges</b> (dark borders), <b>Clean small specks</b> and <b>Rotate 90 degrees</b> as needed. Grey in the preview means transparent.",
       "Choose <b>Keep scanned colour</b> or <b>Single colour</b>, give it a name, set its real <b>Width (mm)</b> and press <b>Save stamp</b>."])
p("<b>Upload ready image...</b> adds an image that already has a transparent background (for example a PNG logo) without cleaning it.")

# ---------------------------------------------------------------- 5
h1("5. Stamp_Doc - stamping PDFs")
steps(["<b>Add PDFs...</b> (any number). Use <b>Remove selected</b> or <b>Clear</b> to change the list.",
       "Choose the <b>Stamp</b>. Leave <b>Pages</b> as <font name='Courier'>all</font> to stamp every page, or type a range such as <font name='Courier'>1,3-5</font>.",
       "Set <b>Size (%)</b>: 100 is the designed size, 150 is one and a half times bigger, 50 is half. Text and borders scale together.",
       "Choose the location (see below).",
       "Tick the optional text you want inside the stamp: <b>Date</b> (format %d-%m-%Y by default), <b>User name</b>, <b>Copy no.</b>",
       "Choose <b>Printable copy</b> or <b>Non-printable</b> (section 12), and the <b>Save location</b> folder and <b>name suffix</b> (default _stamped). A blank folder means the same folder as the original.",
       "Press <b>Stamp PDFs</b>. The log lists each result. One press stamps all listed files."])
h2("Stamp location")
table([["Choice", "How it works"],
       ["Fixed position", "Seven places: top-left, top-center, top-right, middle-center, bottom-left, bottom-center, bottom-right, with a margin in mm. It adapts to each page size and orientation."],
       ["Free position", "Click on the small page picture; the red box shows where the stamp will go. The position scales with each page's size."]], [35, 135])
note("One run uses one stamp at one position. If page 1 needs a different stamp from the others, run twice with different page ranges.")

# ---------------------------------------------------------------- 6
h1("6. Sequences")
p("Use this when one workbook must be issued as several numbered copies. Example: a 10-page workbook, 4 copies numbered 001/26 to 004/26, "
  "gives one 40-page PDF in which every page of copy 1 carries 001/26, every page of copy 2 carries 002/26, and so on.")
steps(["Press <b>Browse...</b> and choose the workbook PDF. The page count is shown.",
       "Enter the <b>Start number</b> and the <b>Number of sets</b>. The <b>end number</b>, the first and last labels and the total pages are calculated for you.",
       "Set the <b>number format</b> on the right (below), the <b>position</b>, margin, font, size and colour.",
       "Choose the output file with <b>Save as...</b> and the security option.",
       "Press <b>Create sequenced PDF</b>."])
table([["Prefix", "Digits", "Suffix", "Start", "First label"],
       ["(none)", "4", "/26", "1", "0001/26"],
       ["(none)", "3", "/26", "1", "001/26"],
       ["QC-", "5", "", "120", "QC-00120"]], [30, 25, 30, 25, 60])
p("Available positions for the number: top-left, top-center, top-right, bottom-left, bottom-center, bottom-right.")

# ---------------------------------------------------------------- 7
h1("7. Batch Sequences")
p("The same as Sequences, for many workbooks at once. <b>Each workbook is numbered independently</b> - nothing carries over from one file to the next.")
table([["Workbook", "Start", "End", "Sets"],
       ["Workbook A", "001/26", "005/26", "5"],
       ["Workbook B", "003/26", "007/26", "5"],
       ["Workbook C", "001/26", "010/26", "10"]], [60, 35, 35, 35])
steps(["Press <b>Add PDFs...</b> to list the workbooks.",
       "New files start at the number in <b>New files start at</b> with the number of <b>sets</b> beside it.",
       "To change one workbook, select it, type its <b>start</b> and <b>end</b> number, and press <b>Apply to selected</b>. Sets = end - start + 1. <b>Apply to all files</b> gives every file the same range.",
       "Set the number format and position on the right (it applies to all files), the output folder and name suffix (default _seq).",
       "Optionally tick <b>Also combine all outputs into one PDF</b>.",
       "Press <b>Create sequenced PDFs</b>."])

# ---------------------------------------------------------------- 8
h1("8. Merge_Edit")
p("Join any number of PDFs into one, and remove or keep chosen pages. With only one file in the list it simply removes or keeps pages.")
steps(["<b>Add PDFs...</b>. Use <b>Move up</b> and <b>Move down</b> to set the order in which they are joined.",
       "Select a file. Under <b>Pages of the selected file</b> choose <b>Remove these pages</b> or <b>Keep only these pages</b>, type the pages, and press <b>Apply to selected</b> (or <b>Apply to all files</b>). The <b>Page rule</b> column shows the result.",
       "Optionally use <b>Pages of the merged result</b> in the same way; here the page numbers count after merging.",
       "Check the count: <i>Pages in ... pages out</i> updates as you type.",
       "Choose the output file and security option, then press <b>Create PDF</b>."])
h2("How to type pages")
table([["Type", "Meaning"],
       ["<font name='Courier'>2</font>", "page 2"],
       ["<font name='Courier'>2,5,9</font>", "pages 2, 5 and 9"],
       ["<font name='Courier'>5-8</font>", "pages 5 to 8"],
       ["<font name='Courier'>3-end</font>", "page 3 to the last page"],
       ["<font name='Courier'>end</font>", "the last page only"],
       ["<font name='Courier'>odd</font>", "pages 1, 3, 5, 7 ..."],
       ["<font name='Courier'>even</font>", "pages 2, 4, 6, 8 ..."],
       ["<font name='Courier'>odd,10</font>", "all odd pages and page 10"]], [45, 125])
p("Page 1 is the first page of that file (or of the merged result). A blank rule changes nothing. Removing every page is refused.")
note("<b>Remove</b> example: remove <i>even</i> from a 4-page file leaves pages 1 and 3. <b>Keep</b> example: keep <i>1-3</i> from a 6-page file leaves pages 1, 2 and 3.", "Examples")

# ---------------------------------------------------------------- 9 / 10
h1("9. Redact")
p("Use Redact to hide names, ID numbers, signatures or any other confidential content before a PDF is shared. "
  "Redaction is <b>permanent</b>: each redacted page is redrawn as a picture with solid black boxes, so the hidden text cannot be copied, searched or recovered.")
steps(["Press <b>Open PDF...</b>. The first page appears. Use <b>Prev</b>, <b>Next</b> or <b>Go to page</b> to move around.",
       "<b>Draw boxes</b>: drag the mouse on the page over what must be hidden. Each box is added to the list. Use <b>Delete selected</b>, <b>Clear this page</b> or <b>Clear all</b> to correct mistakes.",
       "<b>Copy last box to all pages</b> repeats the last box on every page - useful for a name or number in the same place on every page.",
       "<b>Find words</b>: type a word or phrase and press <b>Mark all</b>. Boxes are added on every page where it occurs. This works on PDFs with real text; for scanned pages, draw boxes.",
       "Choose the <b>picture quality</b> (150, 200 or 300 dpi). Keep <b>Remove document properties</b> ticked to drop author and title information.",
       "Tick <b>Keep redacted pages searchable (OCR)</b> if you want the visible text on those pages to stay selectable (needs Tesseract). The black areas are applied first, so hidden words never reach the text layer.",
       "Choose the output file with <b>Save as...</b> and press <b>Create redacted PDF</b>. Open the new file and check every redaction."])
note("Pages you did not mark are copied unchanged and keep their text. Redacted pages lose their bookmarks, links and form fields. "
     "Keep your original file; it is never changed.", "Remember")

h1("10. OCR_Scan")
p("OCR (optical character recognition) reads the text in a picture. e-Stamp turns scanned PDFs or pictures into <b>searchable PDFs</b> "
  "(the page looks the same, with an invisible text layer you can search and copy) and/or plain <b>text files</b>.")
h2("Install Tesseract (once)")
steps(["Download the Windows installer of Tesseract (free) from <font name='Courier'>github.com/UB-Mannheim/tesseract/wiki</font> and install it. Tick the languages you need.",
       "Open the <b>OCR_Scan</b> tab and press <b>Check Tesseract</b>. It shows the version and the installed languages.",
       "If it says not found, press <b>Browse...</b> and select <b>tesseract.exe</b> (usually in C:\\Program Files\\Tesseract-OCR).",
       "Portable option: copy the Tesseract-OCR folder into a folder named <b>tesseract</b> next to e-Stamp."])
note("On Windows 7, if Tesseract will not start, try an older Tesseract 5 installer, or run the OCR step on a newer PC. "
     "The result is an ordinary PDF that opens anywhere.", "Windows 7")
h2("Use it")
steps(["<b>Add files...</b>: scanned PDFs or pictures (JPG, PNG, TIFF, BMP). Multi-page TIFF files are read page by page.",
       "Choose the <b>Language</b>. Use <font name='Courier'>eng</font> for English, or join languages with a plus sign, for example <font name='Courier'>eng+hin</font> (every language must be installed).",
       "Choose the <b>Scan quality (dpi)</b>: 300 is a good choice; 400 can help with small print but is slower.",
       "Tick <b>Create searchable PDF</b> and/or <b>Also create text file</b>. Leave <b>Skip pages that already contain text</b> ticked so good pages are not redone.",
       "Choose the save location and name suffix (default _ocr), and the security option. Press <b>Start OCR</b>. The progress shows the page being read."])
bullets(["For the best result scan pages straight, black on white, at 300 dpi.",
         "Handwriting and very faint print are read poorly. <b>Proofread important numbers</b> before relying on the text.",
         "The searchable PDF can then be stamped, numbered, merged or redacted like any other PDF."])

# ---------------------------------------------------------------- 11
h1("11. A typical GMP workflow")
steps(["<b>Stamp_Designer</b>: make (or import from a scan) your company's stamps once.",
       "<b>Stamp_Doc</b>: stamp the approved workbook with the <b>Master Copy</b> stamp and save it to a folder.",
       "<b>Sequences</b> (one workbook) or <b>Batch Sequences</b> (many): load the saved stamped PDFs, set each number range, and create the numbered copies.",
       "<b>Merge_Edit</b>, if needed: add a cover page, drop blank back pages (even pages), or join workbooks into one issue pack.",
       "<b>Redact</b> confidential details and, for scanned records, run <b>OCR_Scan</b> so they can be searched.",
       "Distribute the final PDFs; choose <b>Non-printable</b> where printing must be controlled."])
p("Stamping and numbering are separate steps. Numbers are added to the PDF you load, so the stamp already on it appears on every numbered set. "
  "If the numbered copies need a different stamp (for example Controlled Copy), stamp the original with that stamp first.")

# ---------------------------------------------------------------- 10
h1("12. Security and limits")
bullets(["<b>Printable copy</b> - no restrictions added.",
         "<b>Non-printable</b> - the PDF is saved with a permissions password that forbids printing and editing. Adobe Reader, Edge, Chrome and most viewers respect this; a few tools do not.",
         "<b>Owner password</b> - leave blank and e-Stamp creates a random one and shows it in the log. Keep it if you may need to unlock the file. Anyone can still open and read the PDF.",
         "<b>Screenshots</b> cannot be blocked inside a PDF file.",
         "<b>Redaction is permanent</b> in the new file, so always keep the original. Check every redacted page before sharing.",
         "PDFs that need a password to open cannot be processed. Remove the password first."])

# ---------------------------------------------------------------- 11
h1("13. Troubleshooting")
table([["Problem", "What to do"],
       ["The program does not start", "Windows 7: install SP1 and the Universal C Runtime update. Source version: check Python 3.8 with tcl/tk is installed. Open <b>estamp_error.log</b> (next to the program) and send it to the developer."],
       ["A message box shows an error", "Read the message; details are also saved in <b>estamp_error.log</b>."],
       ["I cannot see the stamp", "Check the Pages box, the Size (%), and the position. For a scanned stamp, lower the Threshold so the ink is kept; make sure the stamp width in mm is not tiny."],
       ["The scanned stamp has a grey box or speckles", "Raise the Threshold slightly, tick Trim scanner edges and Clean small specks, or re-scan on clean white paper."],
       ["The number overlaps page content", "Choose another position or increase the margin."],
       ["\"File exists\" question", "The output name is already used. Answer No and change the suffix or folder, or Yes to replace that output file."],
       ["\"Output file must be different\"", "The output would overwrite an original. Change the folder or name suffix."],
       ["\"Password protected\" error", "Remove the open-password from that PDF, then try again."],
       ["Check Tesseract says it is not found", "Install Tesseract (section 10) and press Check again, or use Browse to select tesseract.exe. On Windows 7 try an older Tesseract 5 installer."],
       ["OCR text has mistakes", "Re-scan at 300 dpi, straight, black on white, and choose the right Language. Handwriting is not read well. Proofread important numbers."],
       ["Redact: Mark all finds nothing", "Scanned pages contain no text to search. Draw boxes instead, or run OCR_Scan first and then redact the searchable copy."],
       ["Redact says the page renderer is missing", "Run <font name='Courier'>pip install pypdfium2</font> (the .exe already includes it)."],
       ["Antivirus or SmartScreen warns about the .exe", "Unsigned programs built by the developer can trigger this. Allow it if you trust the source."]], [55, 115])

# ---------------------------------------------------------------- 12
h1("14. Files and folders")
table([["Item", "Where"],
       ["Saved stamps", "<b>stamps</b> folder next to the program (one .json file per stamp). Copy it to move your stamps to another PC."],
       ["Stamp images", "<b>stamps\\images</b>"],
       ["Error log", "<b>estamp_error.log</b> next to the program"],
       ["Settings", "<b>settings.json</b> next to the program remembers where Tesseract is and your OCR language."],
       ["Developer photo", "<b>assets\\developer.png</b>"],
       ["This manual", "<b>docs\\e-Stamp_User_Manual.pdf</b> (About tab > Open user manual)"]], [40, 130])

h1("15. About")
p("e-Stamp %s" % eng.APP_VERSION)
p("<i>%s</i>" % CAP)
p("Released under the MIT licence. This is a prototype: please test with copies of your documents and report problems and ideas to the developer.")

# ---------------------------------------------------------------- build
class Doc(BaseDocTemplate):
    def afterFlowable(self, fl):
        if isinstance(fl, Paragraph) and fl.style.name == "H1":
            txt = fl.getPlainText()
            key = "sec_" + "".join(ch for ch in txt if ch.isalnum())
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(txt, key, 0, 0)
            self.notify("TOCEntry", (0, txt, self.page, key))

def footer(c, d):
    c.saveState()
    c.setFont("Helvetica", 8)
    c.setFillColor(GREY)
    c.drawString(20 * mm, 11 * mm, "e-Stamp User Manual  |  " + CAP)
    c.drawRightString(190 * mm, 11 * mm, "Page %d" % d.page)
    c.setStrokeColor(colors.HexColor("#b6c0cc"))
    c.line(20 * mm, 15 * mm, 190 * mm, 15 * mm)
    c.restoreState()

doc = Doc(OUT, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=22 * mm,
          title="e-Stamp User Manual", author="Sayed Mahaboob Subhani")
fr = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
doc.addPageTemplates([PageTemplate(id="cover", frames=[fr]), PageTemplate(id="main", frames=[fr], onPage=footer)])
doc.multiBuild(story)
print("written", OUT)
