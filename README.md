# e-Stamp prototype (Windows 7 / Python 3.8)

## Install (once)
1. Install **Python 3.8.x (32 or 64-bit)** from python.org. It is the last Python that runs on Windows 7 SP1.
   Tick "Add Python to PATH" and keep "tcl/tk" selected (default).
2. Open Command Prompt in this folder and run:  `pip install -r requirements.txt`
3. Run `selftest.py` (optional engine check), then double-click `run_estamp.bat`.

All libraries are free (pypdf = BSD, reportlab = BSD, Pillow = HPND).

## Tabs
- **Stamp_Designer** - shape, text, font, colour, size, line width, angle; save by name; upload company images as stamps. Four GMP starter stamps are created on first run (Controlled, Uncontrolled, Master, Authorized Copy).
- **Stamp_Doc** - add many PDFs, pick a stamp, fixed position (7 presets + margin) or free (click on page), page range, optional date / user name / copy no. inside the stamp, printable or non-printable output, save folder. Originals are never modified; output must be a different file.
- **Sequences** - one workbook PDF, start number, number of sets (end number is calculated), prefix / digits / suffix format, 6 positions. All sets are combined in one PDF.
- **Batch Sequences** - many workbook PDFs, numbering continues across files or is set per file, one output per file, optional combined PDF.

## Notes
- Non-printable uses PDF permissions (honoured by Adobe Reader, Edge, Chrome and most viewers, not by every tool). Screenshots cannot be blocked.
- A random owner password is shown in the log if you leave the field blank; keep it if you need to unlock the file later.
- Saved stamps live in the `stamps` folder next to the program; copy that folder to move stamps between PCs.
- The "Developed by" photo and caption come from `assets/developer.png` and the CAPTION line in `estamp_app.py`.
