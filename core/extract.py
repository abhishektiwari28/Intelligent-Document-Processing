
"""
PDF → text extraction and normalization utilities.
- Prefer pypdf for text; fallback to pdfplumber if page had no text.
- Normalize whitespace, drop repeated headers/footers heuristically.
"""

# core/extract.py
from typing import List
import re
import pdfplumber
from pypdf import PdfReader

HEADER_FOOTER_HINTS = [
    r"^\s*Prospectus.*\d{4}\s*$",
    r"^\s*This document.*$",
]

def _clean_block(block: str) -> str:
    text = re.sub(r"[ \t]+", " ", block)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

def extract_text_from_pdf(path: str) -> str:
    reader = PdfReader(path)
    pages_text = []
    for page in reader.pages:
        t = (page.extract_text() or "").strip()
        pages_text.append(t)
    if any(not p for p in pages_text):
        with pdfplumber.open(path) as pdf:
            for i, page in enumerate(pdf.pages):
                if not pages_text[i]:
                    pages_text[i] = (page.extract_text() or "").strip()
    filtered_pages = []
    for p in pages_text:
        lines = [ln for ln in p.splitlines() if not any(re.match(h, ln) for h in HEADER_FOOTER_HINTS)]
        filtered_pages.append("\n".join(lines))
    full_text = "\n\n".join(filtered_pages)
    return _clean_block(full_text)

def extract_pages_text_from_pdf(path: str) -> List[str]:
    """Return clean text **per page** for page-aware chunking."""
    reader = PdfReader(path)
    pages_text = []
    for page in reader.pages:
        t = (page.extract_text() or "").strip()
        pages_text.append(t)
    if any(not p for p in pages_text):
        with pdfplumber.open(path) as pdf:
            for i, page in enumerate(pdf.pages):
                if not pages_text[i]:
                    pages_text[i] = (page.extract_text() or "").strip()
    filtered_pages = []
    for p in pages_text:
        lines = [ln for ln in p.splitlines() if not any(re.match(h, ln) for h in HEADER_FOOTER_HINTS)]
        filtered_pages.append(_clean_block("\n".join(lines)))
    return filtered_pages
