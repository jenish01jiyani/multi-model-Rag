"""
CAG - Cache-Augmented Generation
Loads all PDF content into LLM context at startup for fast, accurate answers.
"""

import os
import fitz
import pdfplumber
from typing import Dict, List, Optional


class CAGLoader:
    def __init__(self, pdf_directory: str = 'pdfs'):
        self.pdf_directory = pdf_directory
        self.documents: Dict[str, str] = {}
        self.all_text: str = ""
    
    def load_all_pdfs(self) -> None:
        """Load all PDFs and combine their text into context."""
        if not os.path.exists(self.pdf_directory):
            print(f"PDF directory not found: {self.pdf_directory}")
            return
        
        pdf_files = [f for f in os.listdir(self.pdf_directory) if f.lower().endswith('.pdf')]
        
        if not pdf_files:
            print("No PDF files found")
            return
        
        print(f"Loading {len(pdf_files)} PDF file(s)...")
        
        all_content = []
        
        for pdf_file in pdf_files:
            pdf_path = os.path.join(self.pdf_directory, pdf_file)
            text = self._extract_pdf_text(pdf_path)
            
            if text:
                self.documents[pdf_file] = text
                all_content.append(f"=== {pdf_file} ===\n{text}")
                print(f"  Loaded: {pdf_file} ({len(text)} chars)")
        
        self.all_text = "\n\n".join(all_content)
        print(f"Total context size: {len(self.all_text)} characters")
    
    def _extract_pdf_text(self, pdf_path: str) -> str:
        """Extract text from PDF file."""
        text_parts = []
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text and page_text.strip():
                        text_parts.append(page_text.strip())
        except Exception as e:
            print(f"Error with pdfplumber: {e}")
        
        if not text_parts:
            try:
                doc = fitz.open(pdf_path)
                for page in doc:
                    page_text = page.get_text()
                    if page_text and page_text.strip():
                        text_parts.append(page_text.strip())
                doc.close()
            except Exception as e:
                print(f"Error with PyMuPDF: {e}")
        
        return "\n\n".join(text_parts)
    
    def get_context(self) -> str:
        """Get all loaded text as context."""
        return self.all_text
    
    def is_loaded(self) -> bool:
        """Check if PDFs are loaded."""
        return bool(self.all_text)


# Global CAG loader instance
cag_loader = CAGLoader()
