
"""
Chunk long documents so they fit into model context.
Use a simple character-based splitter with overlap.
"""

# core/chunk.py
from typing import List, Dict
from langchain_text_splitters import RecursiveCharacterTextSplitter

def chunk_text(text: str, chunk_size: int = 1600, overlap: int = 200) -> List[Dict]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=overlap,
        separators=["\n\n", "\n", ". ", " "]
    )
    docs = splitter.create_documents([text])
    return [{"content": d.page_content, "meta": d.metadata} for d in docs]

def chunk_pages(pages: List[str], filename: str, chunk_size: int = 1200, overlap: int = 150) -> List[Dict]:
    """Chunk each page; include filename & page num in metadata."""
    out: List[Dict] = []
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=overlap,
        separators=["\n\n", "\n", ". ", " "]
    )
    for i, page_text in enumerate(pages, start=1):
        docs = splitter.create_documents([page_text])
        for d in docs:
            out.append({
                "content": d.page_content,
                "meta": {"source_file": filename, "page": i}
            })
    return out
