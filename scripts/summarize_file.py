
"""
CLI: Summarize a single prospectus PDF into a structured JSON.
Usage:
  python scripts/summarize_file.py data/pdfs/YourProspectus.pdf
"""
import sys, os, json
from textstat import flesch_reading_ease
from core.extract import extract_text_from_pdf
from core.rag import load_index, search
from core.fields import extract_fields
from core.summarize import summarize_sections

INDEX_DIR = "data/index"

QUERIES = {
    "objective":  "fund objective goals returns investment mandate",
    "facts":      "expense ratio nav benchmark minimum investment key facts fund class",
    "strategy":   "investment strategy asset allocation sectors style methodology",
    "risks":      "principal risks risk factors volatility credit risk liquidity risk",
    "fees":       "fees charges expense ratio management fee administration",
    "performance":"historical performance return 1-year 3-year 5-year since inception",
    "exit_load":  "exit load redemption load pre-closure penalty"
}

def main():
    if len(sys.argv) < 2:
        print("Usage: python scripts/summarize_file.py <pdf_path>")
        sys.exit(1)

    pdf_path = sys.argv[1]
    print(f"[summarize] {os.path.basename(pdf_path)}")
    text = extract_text_from_pdf(pdf_path)

    # RAG search per section
    faiss = load_index(INDEX_DIR)
    top_chunks_by_query = {k: search(faiss, v, k=5) for k,v in QUERIES.items()}

    # LLM section summaries
    sections = summarize_sections(top_chunks_by_query)

    # Simple readability
    readability = flesch_reading_ease("\n".join(sections.values()))

    # Quick field extraction (regex)
    fields = extract_fields(text)

    result = {
        "file_name": os.path.basename(pdf_path),
        "sections": sections,
        "highlights": [
            "Summaries are grounded in nearby context via similarity search.",
            "Numbers are indicative; verify against the original tables."
        ],
        "readability_score": readability,
        "extracted_fields": fields,
        "sources": list(set([s for arr in top_chunks_by_query.values() for s in arr[:2]]))
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
