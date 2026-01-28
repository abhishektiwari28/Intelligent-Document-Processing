"""
Document extraction utilities for DOCX and TXT files.
"""

from docx import Document
import re

def extract_text_from_docx(file_path):
    """Extract text from DOCX file"""
    try:
        doc = Document(file_path)
        text_parts = []
        
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text.strip())
        
        # Also extract text from tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        text_parts.append(cell.text.strip())
        
        full_text = "\n\n".join(text_parts)
        return _clean_text(full_text)
        
    except Exception as e:
        return f"Error extracting text from DOCX: {str(e)}"

def extract_text_from_txt(file_path):
    """Extract text from TXT file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            text = file.read()
        return _clean_text(text)
        
    except UnicodeDecodeError:
        # Try with different encoding
        try:
            with open(file_path, 'r', encoding='latin-1') as file:
                text = file.read()
            return _clean_text(text)
        except Exception as e:
            return f"Error reading TXT file: {str(e)}"
    except Exception as e:
        return f"Error extracting text from TXT: {str(e)}"

def _clean_text(text):
    """Clean and normalize text"""
    # Normalize whitespace
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

def is_docx_file(filename):
    """Check if file is a DOCX file"""
    return filename.lower().endswith('.docx')

def is_txt_file(filename):
    """Check if file is a TXT file"""
    return filename.lower().endswith('.txt')