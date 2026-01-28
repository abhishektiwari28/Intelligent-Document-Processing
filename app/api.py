
"""
REST API:
- POST /summarize : multipart PDF upload → sectioned summary JSON
- POST /extract_fields : multipart PDF upload → regex-based key fields
Run locally:
  uvicorn app.api:app --reload --port 8080
"""
import io, os
from fastapi import FastAPI, UploadFile, File
from app.schemas import ProspectusSummary, ProspectusSections, ExtractedFields
from core.extract import extract_text_from_pdf
from core.document_extract import extract_text_from_docx, extract_text_from_txt, is_docx_file, is_txt_file
from core.ocr import is_image_file, extract_text_from_image
from core.rag import load_index, search
from core.summarize import summarize_sections
from core.fields import extract_fields
import textstat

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

app = FastAPI(title="Prospectus AI", version="0.1.0")

@app.get("/health")
def health():
    return {"ok": True}

@app.post("/summarize", response_model=ProspectusSummary)
async def summarize(file: UploadFile = File(...)):
    # Save in-memory to a temp path (for pypdf/pdfplumber)
    raw = await file.read()
    tmp_path = f"/tmp/{file.filename}"
    with open(tmp_path, "wb") as f:
        f.write(raw)

    # Extract text based on file type
    if is_image_file(file.filename):
        text = extract_text_from_image(tmp_path)
    elif is_docx_file(file.filename):
        text = extract_text_from_docx(tmp_path)
    elif is_txt_file(file.filename):
        text = extract_text_from_txt(tmp_path)
    else:
        text = extract_text_from_pdf(tmp_path)
    faiss = load_index(INDEX_DIR)

    top_chunks_by_query = {k: search(faiss, v, k=5) for k, v in QUERIES.items()}
    sections_dict = summarize_sections(top_chunks_by_query)
    readability = textstat.flesch_reading_ease("\n".join(sections_dict.values()))

    return ProspectusSummary(
        file_name=file.filename,
        sections=ProspectusSections(**sections_dict),
        highlights=[
            "LLM answers grounded via RAG over the prospectus.",
            "Verify numbers in official KIM/fact sheet for compliance."
        ],
        readability_score=readability,
        sources=list(set([s for arr in top_chunks_by_query.values() for s in arr[:2]]))
    )

@app.post("/extract_fields", response_model=ExtractedFields)
async def fields(file: UploadFile = File(...)):
    raw = await file.read()
    tmp_path = f"/tmp/{file.filename}"
    with open(tmp_path, "wb") as f:
        f.write(raw)

    # Extract text based on file type
    if is_image_file(file.filename):
        text = extract_text_from_image(tmp_path)
    elif is_docx_file(file.filename):
        text = extract_text_from_docx(tmp_path)
    elif is_txt_file(file.filename):
        text = extract_text_from_txt(tmp_path)
    else:
        text = extract_text_from_pdf(tmp_path)
    fx = extract_fields(text)
    return ExtractedFields(file_name=file.filename, **fx)
