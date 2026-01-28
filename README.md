# Intelligent Mutual Fund Prospectus Document Processing (UC380)

An AI-powered application for analyzing mutual fund prospectus documents using RAG (Retrieval Augmented Generation), document extraction, and comparison features.

## Features

- **PDF Analysis**: Upload mutual fund prospectus PDFs for automated analysis
- **Document Comparison**: Compare two funds side-by-side
- **RAG-based Q&A**: Ask questions about fund documents
- **Key Facts Extraction**: Automatically extract expense ratios, NAV, benchmarks
- **Performance Analysis**: Historical returns and risk assessment
- **Market Data Integration**: Live market indices and rates
- **Multiple Interfaces**: Web (Flask), Streamlit UI, and FastAPI backend

## Prerequisites

- Python 3.8 or higher
- Google Cloud Platform account (for Vertex AI)
- Git

## Installation & Setup

### 1. Clone Repository
```bash
git clone <your-repo-url>
cd UC380-IntelligentMutualFund
```

### 2. Create Virtual Environment
```bash
# Windows
python -m venv .venv
.\.venv\Scripts\activate

# Linux/Mac
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
pip install -r requirements_ocr.txt
```

### 3.1. Install Tesseract OCR (Required for image processing)

**Windows:**
1. Download from: https://github.com/UB-Mannheim/tesseract/wiki
2. Install to default location (`C:\Program Files\Tesseract-OCR\`)
3. Add to system PATH or the application will auto-detect

**Linux:**
```bash
sudo apt-get install tesseract-ocr
```

**Mac:**
```bash
brew install tesseract
```

### 4. Configure Google Cloud Credentials

**Option A: Application Default Credentials (Recommended)**
```bash
gcloud auth application-default login
```

**Option B: Service Account Key**
1. Download service account key from Google Cloud Console
2. Set environment variable:
```bash
set GOOGLE_APPLICATION_CREDENTIALS=C:\path\to\your\service-account-key.json
```

### 5. Environment Configuration
```bash
# Copy environment template
copy .env.example .env

# Edit .env file with your settings:
# GOOGLE_CLOUD_PROJECT=your-project-id
# GOOGLE_CLOUD_LOCATION=us-central1
# EMBEDDINGS_PROVIDER=vertex
```

### 6. Prepare Data (Important)
```bash
# Build FAISS index for RAG functionality
# Make sure you're in the project root directory
python scripts/ingest.py
```

## Running the Application

### Option 1: Streamlit UI (Recommended)
```bash
streamlit run ui/main.py
```
- **Access**: http://localhost:8501
- **Features**: Full-featured interface with document comparison, visualizations, Q&A

### Option 2: Flask Web Interface
```bash
python run_web.py
```
- **Access**: http://localhost:5000
- **Features**: Simple web interface for document analysis

### Option 3: FastAPI Backend
```bash
python -m uvicorn app.api:app --reload
```
- **Access**: http://localhost:8000
- **Features**: REST API endpoints for integration
- **Docs**: http://localhost:8000/docs

## Usage Guide

### 1. Document Analysis
1. Upload a mutual fund prospectus PDF
2. View automated analysis including:
   - Fund objective and strategy
   - Key facts (NAV, expense ratio, benchmark)
   - Risk factors
   - Performance history
   - Fee structure

### 2. Document Comparison
1. Enable "Compare two documents" in sidebar
2. Upload two PDF files
3. View side-by-side comparison with recommendations

### 3. Q&A Feature
1. Upload document
2. Go to "Ask a Question" tab
3. Type questions like:
   - "What is the expense ratio?"
   - "What are the main risks?"
   - "How has the fund performed?"

## Project Structure

```
UC380-IntelligentMutualFund/
├── app/                    # FastAPI application
├── core/                   # Core processing modules
│   ├── extract.py         # PDF text extraction
│   ├── rag.py            # RAG implementation
│   ├── summarize.py      # Document summarization
│   └── qa.py             # Question answering
├── data/                   # Data storage
│   ├── pdfs/             # Input PDF files
│   └── index/            # FAISS index files
├── ui/                     # Streamlit interface
├── web/                    # Flask web interface
├── scripts/               # Utility scripts
└── requirements.txt       # Dependencies
```

## Troubleshooting

### Common Issues

**1. "No specific information found" Error**

This happens when the RAG system can't find relevant content. Try these steps:

```bash
# Step 1: Rebuild FAISS index (from project root)
python scripts/ingest.py

# Step 2: Check if PDFs are in the right location
dir data\pdfs\*.pdf

# Step 3: Verify Google Cloud authentication
gcloud auth application-default login

# Step 4: Test with a simple PDF first
# Use one of the existing PDFs like ICICI.pdf or HDFC.pdf
```

**If still not working:**
- Check your `.env` file has correct Google Cloud project settings
- Ensure you have Vertex AI API enabled in Google Cloud Console
- Try using `EMBEDDINGS_PROVIDER=local` in `.env` for testing

**2. Google Cloud Authentication**
```bash
# Check authentication
gcloud auth list

# Re-authenticate if needed
gcloud auth application-default login
```

**3. Missing Dependencies**
```bash
# Install OCR dependencies
pip install -r requirements_ocr.txt

# Install specific packages
pip install streamlit pandas plotly
```

**5. OCR/Tesseract Issues**
```bash
# Windows: Ensure Tesseract is installed and in PATH
# Check if tesseract is accessible:
tesseract --version

# If not found, install from: https://github.com/UB-Mannheim/tesseract/wiki
```

**4. Port Already in Use**
```bash
# Use different port
streamlit run ui/main.py --server.port 8502
```

### Environment Variables

Required variables in `.env`:
```
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1
EMBEDDINGS_PROVIDER=vertex
LOCAL_EMBED_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

## Development

### Adding New PDFs
1. Place PDF files in `data/pdfs/` directory
2. Run ingestion script: `python scripts/ingest.py`
3. Restart the application

### Customizing Analysis
- Modify `core/fields.py` for field extraction patterns
- Update `core/summarize.py` for section summarization
- Edit `ui/main.py` for UI customizations

## Support

For issues and questions:
1. Check the troubleshooting section above
2. Verify all dependencies are installed
3. Ensure Google Cloud credentials are properly configured
4. Check that FAISS index is built successfully










## Quick Setup & Run Commands

### After Git Clone:
```bash
cd project-folder
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -r requirements_ocr.txt
python scripts/ingest.py
```

### Frontend (Web UI):
```bash
.venv\Scripts\activate
python run_web.py
```
**Access**: http://localhost:5000

### Backend (API Only):
```bash
.venv\Scripts\activate
python -m uvicorn app.api:app --reload
```
**Access**: http://localhost:8000

### Alternative UI:
```bash
.venv\Scripts\activate
streamlit run ui/main.py
```
**Access**: http://localhost:8501
