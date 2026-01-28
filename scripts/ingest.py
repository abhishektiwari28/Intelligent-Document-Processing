
"""
CLI: Build a FAISS index from PDFs in data/pdfs and save to data/index.
Usage:
  python scripts/ingest.py
"""

# scripts/ingest.py
import glob, os, sys

# Add project root to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.extract import extract_pages_text_from_pdf
from core.chunk import chunk_pages
from core.rag import build_index, save_index

PDF_DIR = "data/pdfs"
INDEX_DIR = "data/index"

def main():
    all_chunks = []
    for path in glob.glob(os.path.join(PDF_DIR, "*.pdf")):
        fname = os.path.basename(path)
        print(f"[ingest] reading {fname}")
        pages = extract_pages_text_from_pdf(path)
        chunks = chunk_pages(pages, filename=fname, chunk_size=1200, overlap=150)
        all_chunks.extend(chunks)

    print(f"[ingest] total chunks: {len(all_chunks)}")
    faiss = build_index(all_chunks)
    save_index(faiss, INDEX_DIR)
    print(f"[ingest] saved FAISS index to {INDEX_DIR}")

if __name__ == "__main__":
    main()
