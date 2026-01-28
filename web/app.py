from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import sys, os, time
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.extract import extract_text_from_pdf
from core.ocr import extract_text_from_image, is_image_file
from core.document_extract import extract_text_from_docx, extract_text_from_txt, is_docx_file, is_txt_file
from core.rag import load_index, search
from core.summarize import summarize_sections
from core.fields import extract_fields
from core.qa import answer_question
from textstat import flesch_reading_ease
import tempfile
import json
from typing import Dict, List

app = Flask(__name__)
CORS(app)

INDEX_DIR = "data/index"
QUERIES = {
    "objective": "fund objective goals returns investment mandate",
    "facts": "expense ratio nav benchmark minimum investment key facts fund class",
    "strategy": "investment strategy asset allocation sectors style methodology",
    "risks": "principal risks risk factors volatility credit risk liquidity risk",
    "fees": "fees charges expense ratio management fee administration",
    "performance": "historical performance return 1-year 3-year 5-year since inception",
    "exit_load": "exit load redemption load pre-closure penalty"
}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/upload', methods=['POST'])
def upload_file():
    tmp_file_path = None
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Save file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            tmp_file_path = tmp_file.name
            file.save(tmp_file_path)
        
        # Process the file based on type
        if is_image_file(file.filename):
            text = extract_text_from_image(tmp_file_path)
        elif is_docx_file(file.filename):
            text = extract_text_from_docx(tmp_file_path)
        elif is_txt_file(file.filename):
            text = extract_text_from_txt(tmp_file_path)
        else:
            text = extract_text_from_pdf(tmp_file_path)
        
        try:
            from core.rag import load_index
            faiss = load_index(INDEX_DIR)
            top_chunks_by_query = {k: search(faiss, v, k=3) for k, v in QUERIES.items()}
            sections = summarize_sections(top_chunks_by_query)
        except:
            sections = {
                "objective": text[:500] if text else "No text extracted",
                "facts": text[500:1000] if len(text) > 500 else "No additional text",
                "strategy": text[1000:1500] if len(text) > 1000 else "No additional text",
                "risks": text[1500:2000] if len(text) > 1500 else "No additional text",
                "fees": text[2000:2500] if len(text) > 2000 else "No additional text",
                "performance": text[2500:3000] if len(text) > 2500 else "No additional text",
                "exit_load": text[3000:3500] if len(text) > 3000 else "No additional text"
            }
        
        fields = extract_fields(text)
        readability = flesch_reading_ease("\n".join(sections.values()))
        
        # Detect fund category and get benchmarks
        category = detect_fund_category(sections, fields)
        benchmarks = get_category_benchmarks().get(category, {})
        
        return jsonify({
            'success': True,
            'filename': file.filename,
            'sections': sections,
            'fields': fields,
            'readability': readability,
            'category': category,
            'benchmarks': benchmarks
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        # Clean up temporary file with error handling
        if tmp_file_path and os.path.exists(tmp_file_path):
            try:
                os.unlink(tmp_file_path)
            except (OSError, PermissionError):
                # If we can't delete immediately, try again after a short delay
                import time
                time.sleep(0.1)
                try:
                    os.unlink(tmp_file_path)
                except (OSError, PermissionError):
                    # If still can't delete, log it but don't fail the request
                    print(f"Warning: Could not delete temporary file {tmp_file_path}")

@app.route('/api/compare', methods=['POST'])
def compare_files():
    tmp_files = []
    try:
        if 'file1' not in request.files or 'file2' not in request.files:
            return jsonify({'error': 'Two files required for comparison'}), 400
        
        file1 = request.files['file1']
        file2 = request.files['file2']
        
        results = {}
        
        for i, file in enumerate([file1, file2], 1):
            with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
                tmp_file_path = tmp_file.name
                tmp_files.append(tmp_file_path)
                file.save(tmp_file_path)
            
            # Process file based on type
            if is_image_file(file.filename):
                text = extract_text_from_image(tmp_file_path)
            elif is_docx_file(file.filename):
                text = extract_text_from_docx(tmp_file_path)
            elif is_txt_file(file.filename):
                text = extract_text_from_txt(tmp_file_path)
            else:
                text = extract_text_from_pdf(tmp_file_path)
            
            # Extract sections directly from the document text instead of using RAG
            sections = extract_sections_from_text(text, QUERIES)
            
            fields = extract_fields(text)
            readability = flesch_reading_ease("\n".join(sections.values()))
            
            # Detect fund category
            category = detect_fund_category(sections, fields)
            benchmarks = get_category_benchmarks().get(category, {})
            
            results[f'fund{i}'] = {
                'filename': file.filename,
                'sections': sections,
                'fields': fields,
                'readability': readability,
                'category': category,
                'benchmarks': benchmarks
            }
        
        return jsonify({
            'success': True,
            'comparison': results
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        # Clean up all temporary files with error handling
        for tmp_file_path in tmp_files:
            if os.path.exists(tmp_file_path):
                try:
                    os.unlink(tmp_file_path)
                except (OSError, PermissionError):
                    # If we can't delete immediately, try again after a short delay
                    import time
                    time.sleep(0.1)
                    try:
                        os.unlink(tmp_file_path)
                    except (OSError, PermissionError):
                        # If still can't delete, log it but don't fail the request
                        print(f"Warning: Could not delete temporary file {tmp_file_path}")

@app.route('/api/qa', methods=['POST'])
def qa_endpoint():
    try:
        data = request.get_json()
        question = data.get('question', '')
        
        if not question:
            return jsonify({'error': 'No question provided'}), 400
        
        # Use the QA module to answer the question
        try:
            from core.rag import load_index
            faiss = load_index(INDEX_DIR)
            answer = answer_question(faiss, question)
        except:
            answer = "I'm sorry, I couldn't find a relevant answer in the document. Please try rephrasing your question."
        
        return jsonify({
            'success': True,
            'answer': answer
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def detect_fund_category(sections: Dict[str, str], fields: Dict[str, str]) -> str:
    """Detect fund category based on content analysis"""
    text = " ".join(sections.values()).lower()
    
    equity_keywords = ['equity', 'stock', 'shares', 'large cap', 'mid cap', 'small cap', 'growth', 'value']
    debt_keywords = ['debt', 'bond', 'fixed income', 'government securities', 'corporate bonds', 'duration']
    hybrid_keywords = ['hybrid', 'balanced', 'asset allocation', 'equity and debt', 'dynamic']
    
    equity_score = sum(1 for word in equity_keywords if word in text)
    debt_score = sum(1 for word in debt_keywords if word in text)
    hybrid_score = sum(1 for word in hybrid_keywords if word in text)
    
    if hybrid_score > 0 or (equity_score > 0 and debt_score > 0):
        return "Hybrid"
    elif equity_score > debt_score:
        return "Equity"
    elif debt_score > 0:
        return "Debt"
    else:
        return "Other"

def extract_sections_from_text(text: str, queries: Dict[str, str]) -> Dict[str, str]:
    """Extract sections directly from document text using keyword matching"""
    sections = {}
    text_lower = text.lower()
    
    for section_name, keywords in queries.items():
        keyword_list = keywords.split()
        
        # Find paragraphs containing these keywords
        paragraphs = text.split('\n\n')
        relevant_paragraphs = []
        
        for paragraph in paragraphs:
            paragraph_lower = paragraph.lower()
            keyword_matches = sum(1 for keyword in keyword_list if keyword in paragraph_lower)
            
            if keyword_matches >= 2:  # At least 2 keywords match
                relevant_paragraphs.append(paragraph.strip())
        
        if relevant_paragraphs:
            # Take the most relevant paragraphs (up to 3)
            sections[section_name] = '\n\n'.join(relevant_paragraphs[:3])
        else:
            # Fallback: search for individual keywords
            for keyword in keyword_list:
                if keyword in text_lower:
                    # Find the paragraph containing this keyword
                    for paragraph in paragraphs:
                        if keyword in paragraph.lower() and len(paragraph.strip()) > 50:
                            sections[section_name] = paragraph.strip()[:500]
                            break
                    break
            
            if section_name not in sections:
                sections[section_name] = f"No specific {section_name.replace('_', ' ')} information found in this document."
    
    return sections

def get_category_benchmarks() -> Dict[str, Dict]:
    """Mock market data - in real implementation, fetch from API"""
    return {
        "Equity": {
            "avg_expense_ratio": 1.8,
            "avg_return_1y": 12.5,
            "avg_return_3y": 15.2,
            "benchmark": "NIFTY 50",
            "risk_level": "High"
        },
        "Debt": {
            "avg_expense_ratio": 0.8,
            "avg_return_1y": 6.2,
            "avg_return_3y": 7.1,
            "benchmark": "CRISIL Composite Bond Fund Index",
            "risk_level": "Low"
        },
        "Hybrid": {
            "avg_expense_ratio": 1.2,
            "avg_return_1y": 9.8,
            "avg_return_3y": 11.5,
            "benchmark": "CRISIL Hybrid 35+65 - Aggressive Index",
            "risk_level": "Moderate"
        }
    }

if __name__ == '__main__':
    app.run(debug=True, port=5000)