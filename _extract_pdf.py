"""Extract the uploaded sample report PDF to plain text for review."""
import sys
from pathlib import Path

PDF = Path(r"C:\Users\ADMIN\AppData\Roaming\Claude\local-agent-mode-sessions\162a5d76-70ee-4717-8b71-844340c29e78\062f0cb8-2ace-4769-a7b6-3ea65faa62c6\local_31bd3f53-6dea-4b04-9b7a-596dd40fc46f\uploads\Copy of CSC 416 project report-72a416aa.pdf")

if not PDF.exists():
    print("NOT FOUND:", PDF)
    sys.exit(1)

# Try several PDF backends in order of preference
text = None
for backend in ("pypdf", "PyPDF2", "pdfplumber", "fitz"):
    try:
        if backend == "pypdf":
            from pypdf import PdfReader
            pages = [p.extract_text() or "" for p in PdfReader(str(PDF)).pages]
        elif backend == "PyPDF2":
            from PyPDF2 import PdfReader
            pages = [p.extract_text() or "" for p in PdfReader(str(PDF)).pages]
        elif backend == "pdfplumber":
            import pdfplumber
            with pdfplumber.open(str(PDF)) as pdf:
                pages = [p.extract_text() or "" for p in pdf.pages]
        else:
            import fitz
            doc = fitz.open(str(PDF))
            pages = [doc[i].get_text() for i in range(len(doc))]
        text = pages
        print(f"USED: {backend}  PAGES: {len(pages)}")
        break
    except Exception as exc:
        print(f"backend {backend} failed: {exc}")

if text is None:
    print("NO PDF BACKEND WORKED")
    sys.exit(2)

OUT = Path(r"C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_sample_report.txt")
OUT.write_text("\n\n".join(f"===== PAGE {i+1} =====\n{p}" for i, p in enumerate(text)),
               encoding="utf-8")
print("WROTE:", OUT, "chars:", OUT.stat().st_size)
