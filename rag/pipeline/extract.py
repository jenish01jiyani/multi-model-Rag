import fitz
import pdfplumber
from typing import Dict


def extract_text_from_pdf(pdf_path: str) -> Dict[int, str]:
    pages = {}
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages):
                text = page.extract_text()
                if text and text.strip():
                    pages[page_num + 1] = text.strip()
        
        if not pages:
            doc = fitz.open(pdf_path)
            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text()
                if text and text.strip():
                    pages[page_num + 1] = text.strip()
            doc.close()
    except Exception as e:
        print(f"Error extracting PDF: {e}")
    
    return pages
