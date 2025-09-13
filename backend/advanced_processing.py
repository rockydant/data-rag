"""
Advanced Document Processing Service
Provides OCR, table extraction, and code highlighting capabilities
"""

import os
import re
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime

try:
    import pytesseract
    from PIL import Image
    from pdf2image import convert_from_path
    import tabula
    import pandas as pd
    from docx import Document as DocxDocument
    ADVANCED_PROCESSING_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ Advanced processing dependencies not available: {e}")
    ADVANCED_PROCESSING_AVAILABLE = False

class AdvancedDocumentProcessor:
    """Advanced document processing with OCR, table extraction, and code highlighting"""
    
    def __init__(self):
        self.available = ADVANCED_PROCESSING_AVAILABLE
        if not self.available:
            print("⚠️ Advanced document processing not available - missing dependencies")
    
    def extract_text_with_ocr(self, file_path: str) -> Dict[str, Any]:
        """Extract text from image-based PDFs using OCR"""
        if not self.available:
            return {"error": "Advanced processing not available"}
        
        try:
            if not file_path.lower().endswith('.pdf'):
                return {"error": "OCR only supported for PDF files"}
            
            # Convert PDF to images
            images = convert_from_path(file_path, dpi=300)
            
            extracted_text = []
            ocr_results = []
            
            for i, image in enumerate(images):
                # Perform OCR on each page
                page_text = pytesseract.image_to_string(image, lang='eng')
                extracted_text.append(page_text)
                
                # Get detailed OCR data
                ocr_data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
                ocr_results.append({
                    "page": i + 1,
                    "text": page_text,
                    "confidence": self._calculate_confidence(ocr_data),
                    "word_count": len(page_text.split())
                })
            
            full_text = "\n\n".join(extracted_text)
            
            return {
                "success": True,
                "text": full_text,
                "pages_processed": len(images),
                "ocr_results": ocr_results,
                "method": "ocr",
                "total_words": len(full_text.split())
            }
            
        except Exception as e:
            return {"error": f"OCR processing failed: {str(e)}"}
    
    def extract_tables(self, file_path: str) -> Dict[str, Any]:
        """Extract tables from PDF documents"""
        if not self.available:
            return {"error": "Advanced processing not available"}
        
        try:
            if not file_path.lower().endswith('.pdf'):
                return {"error": "Table extraction only supported for PDF files"}
            
            # Extract tables using tabula
            tables = tabula.read_pdf(file_path, pages='all', multiple_tables=True)
            
            extracted_tables = []
            for i, table in enumerate(tables):
                if not table.empty:
                    # Convert table to dictionary
                    table_data = {
                        "table_id": i + 1,
                        "rows": len(table),
                        "columns": len(table.columns),
                        "data": table.to_dict('records'),
                        "columns": list(table.columns),
                        "summary": self._summarize_table(table)
                    }
                    extracted_tables.append(table_data)
            
            return {
                "success": True,
                "tables": extracted_tables,
                "total_tables": len(extracted_tables),
                "method": "tabula"
            }
            
        except Exception as e:
            return {"error": f"Table extraction failed: {str(e)}"}
    
    def extract_code_blocks(self, text: str) -> Dict[str, Any]:
        """Extract and highlight code blocks from text"""
        try:
            # Common code block patterns
            code_patterns = [
                r'```(\w+)?\n(.*?)\n```',  # Markdown code blocks
                r'`([^`]+)`',  # Inline code
                r'<code>(.*?)</code>',  # HTML code tags
                r'<pre>(.*?)</pre>',  # HTML pre tags
            ]
            
            code_blocks = []
            highlighted_text = text
            
            for pattern in code_patterns:
                matches = re.finditer(pattern, text, re.DOTALL | re.IGNORECASE)
                for match in matches:
                    if pattern.startswith('```'):
                        language = match.group(1) or 'text'
                        code = match.group(2)
                    else:
                        language = 'text'
                        code = match.group(1)
                    
                    code_block = {
                        "language": language,
                        "code": code.strip(),
                        "start": match.start(),
                        "end": match.end(),
                        "length": len(code.strip())
                    }
                    code_blocks.append(code_block)
            
            # Highlight code in text
            for block in reversed(code_blocks):  # Reverse to maintain positions
                highlighted_text = (
                    highlighted_text[:block["start"]] +
                    f'<code class="code-block" data-language="{block["language"]}">{block["code"]}</code>' +
                    highlighted_text[block["end"]:]
                )
            
            return {
                "success": True,
                "code_blocks": code_blocks,
                "total_blocks": len(code_blocks),
                "highlighted_text": highlighted_text,
                "languages": list(set(block["language"] for block in code_blocks))
            }
            
        except Exception as e:
            return {"error": f"Code extraction failed: {str(e)}"}
    
    def extract_metadata(self, file_path: str) -> Dict[str, Any]:
        """Extract metadata from various document types"""
        try:
            metadata = {
                "file_path": file_path,
                "file_name": os.path.basename(file_path),
                "file_size": os.path.getsize(file_path),
                "file_extension": os.path.splitext(file_path)[1].lower(),
                "created_at": datetime.fromtimestamp(os.path.getctime(file_path)).isoformat(),
                "modified_at": datetime.fromtimestamp(os.path.getmtime(file_path)).isoformat()
            }
            
            if file_path.lower().endswith('.pdf'):
                # PDF-specific metadata
                try:
                    import PyPDF2
                    with open(file_path, 'rb') as file:
                        pdf_reader = PyPDF2.PdfReader(file)
                        metadata.update({
                            "pages": len(pdf_reader.pages),
                            "title": pdf_reader.metadata.get('/Title', '') if pdf_reader.metadata else '',
                            "author": pdf_reader.metadata.get('/Author', '') if pdf_reader.metadata else '',
                            "subject": pdf_reader.metadata.get('/Subject', '') if pdf_reader.metadata else '',
                            "creator": pdf_reader.metadata.get('/Creator', '') if pdf_reader.metadata else ''
                        })
                except Exception as e:
                    metadata["pdf_metadata_error"] = str(e)
            
            elif file_path.lower().endswith('.docx'):
                # DOCX-specific metadata
                try:
                    doc = DocxDocument(file_path)
                    metadata.update({
                        "title": doc.core_properties.title or '',
                        "author": doc.core_properties.author or '',
                        "subject": doc.core_properties.subject or '',
                        "created": doc.core_properties.created.isoformat() if doc.core_properties.created else '',
                        "modified": doc.core_properties.modified.isoformat() if doc.core_properties.modified else ''
                    })
                except Exception as e:
                    metadata["docx_metadata_error"] = str(e)
            
            return {
                "success": True,
                "metadata": metadata
            }
            
        except Exception as e:
            return {"error": f"Metadata extraction failed: {str(e)}"}
    
    def process_document_advanced(self, file_path: str) -> Dict[str, Any]:
        """Comprehensive document processing with all advanced features"""
        if not self.available:
            return {"error": "Advanced processing not available"}
        
        try:
            results = {
                "file_path": file_path,
                "processing_timestamp": datetime.now().isoformat(),
                "features": {}
            }
            
            # Extract metadata
            metadata_result = self.extract_metadata(file_path)
            results["features"]["metadata"] = metadata_result
            
            # Extract text (try OCR for PDFs)
            if file_path.lower().endswith('.pdf'):
                # Try regular text extraction first
                try:
                    import PyPDF2
                    with open(file_path, 'rb') as file:
                        pdf_reader = PyPDF2.PdfReader(file)
                        text = ""
                        for page in pdf_reader.pages:
                            text += page.extract_text() + "\n"
                    
                    if len(text.strip()) < 100:  # If text is too short, try OCR
                        ocr_result = self.extract_text_with_ocr(file_path)
                        results["features"]["text_extraction"] = ocr_result
                    else:
                        results["features"]["text_extraction"] = {
                            "success": True,
                            "text": text,
                            "method": "pdf_extraction",
                            "total_words": len(text.split())
                        }
                except Exception as e:
                    # Fallback to OCR
                    ocr_result = self.extract_text_with_ocr(file_path)
                    results["features"]["text_extraction"] = ocr_result
            else:
                # For non-PDF files, use regular text extraction
                with open(file_path, 'r', encoding='utf-8') as file:
                    text = file.read()
                results["features"]["text_extraction"] = {
                    "success": True,
                    "text": text,
                    "method": "file_reading",
                    "total_words": len(text.split())
                }
            
            # Extract tables (PDF only)
            if file_path.lower().endswith('.pdf'):
                table_result = self.extract_tables(file_path)
                results["features"]["tables"] = table_result
            
            # Extract code blocks
            text_content = results["features"]["text_extraction"].get("text", "")
            if text_content:
                code_result = self.extract_code_blocks(text_content)
                results["features"]["code_blocks"] = code_result
            
            return {
                "success": True,
                "results": results
            }
            
        except Exception as e:
            return {"error": f"Advanced processing failed: {str(e)}"}
    
    def _calculate_confidence(self, ocr_data: Dict) -> float:
        """Calculate average confidence from OCR data"""
        confidences = [int(conf) for conf in ocr_data['conf'] if int(conf) > 0]
        return sum(confidences) / len(confidences) if confidences else 0.0
    
    def _summarize_table(self, table: pd.DataFrame) -> Dict[str, Any]:
        """Generate a summary of table contents"""
        try:
            return {
                "shape": table.shape,
                "column_types": table.dtypes.to_dict(),
                "has_numeric_data": any(table.select_dtypes(include=['number']).columns),
                "has_text_data": any(table.select_dtypes(include=['object']).columns),
                "null_values": table.isnull().sum().to_dict(),
                "sample_data": table.head(3).to_dict('records')
            }
        except Exception as e:
            return {"error": str(e)}


# Global instance
advanced_processor = AdvancedDocumentProcessor()
