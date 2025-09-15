"""
Enhanced File Processor for Multiple File Types
Supports: PDF, DOCX, TXT, CSV, Excel, Images, Code files
"""
import os
import io
import mimetypes
import chardet
from typing import Dict, Any, Optional, List
import logging

# Document processing
try:
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

# Data processing
try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False

try:
    import openpyxl
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False

# Image processing
try:
    from PIL import Image
    import pytesseract
    IMAGE_AVAILABLE = True
except ImportError:
    IMAGE_AVAILABLE = False

# File type detection
try:
    import magic
    MAGIC_AVAILABLE = True
except ImportError:
    MAGIC_AVAILABLE = False

logger = logging.getLogger(__name__)

class EnhancedFileProcessor:
    """Enhanced file processor supporting multiple file types"""
    
    def __init__(self):
        self.supported_types = {
            # Text files
            'txt': self._process_text_file,
            'md': self._process_text_file,
            'rtf': self._process_text_file,
            
            # Documents
            'pdf': self._process_pdf_file,
            'docx': self._process_docx_file,
            'doc': self._process_docx_file,
            
            # Data files
            'csv': self._process_csv_file,
            'xlsx': self._process_excel_file,
            'xls': self._process_excel_file,
            
            # Images
            'png': self._process_image_file,
            'jpg': self._process_image_file,
            'jpeg': self._process_image_file,
            'gif': self._process_image_file,
            'bmp': self._process_image_file,
            'tiff': self._process_image_file,
            'webp': self._process_image_file,
            
            # Code files
            'py': self._process_code_file,
            'js': self._process_code_file,
            'ts': self._process_code_file,
            'html': self._process_code_file,
            'htm': self._process_code_file,
            'css': self._process_code_file,
            'scss': self._process_code_file,
            'json': self._process_code_file,
            'xml': self._process_code_file,
            'yaml': self._process_code_file,
            'yml': self._process_code_file,
            'sql': self._process_code_file,
            'sh': self._process_code_file,
            'bash': self._process_code_file,
            'cpp': self._process_code_file,
            'c': self._process_code_file,
            'java': self._process_code_file,
            'php': self._process_code_file,
            'rb': self._process_code_file,
            'go': self._process_code_file,
            'rs': self._process_code_file,
            'swift': self._process_code_file,
            'kt': self._process_code_file,
            'scala': self._process_code_file,
            'r': self._process_code_file,
            'matlab': self._process_code_file,
            'm': self._process_code_file,
        }
    
    def get_file_type(self, filename: str) -> str:
        """Get file type from filename"""
        _, ext = os.path.splitext(filename.lower())
        return ext.lstrip('.')
    
    def is_supported(self, filename: str) -> bool:
        """Check if file type is supported"""
        file_type = self.get_file_type(filename)
        return file_type in self.supported_types
    
    def get_supported_types(self) -> List[str]:
        """Get list of supported file types"""
        return list(self.supported_types.keys())
    
    def process_file(self, file_path: str, file_content: bytes = None) -> Dict[str, Any]:
        """Process file and extract text content"""
        try:
            filename = os.path.basename(file_path)
            file_type = self.get_file_type(filename)
            
            if not self.is_supported(filename):
                return {
                    "success": False,
                    "error": f"Unsupported file type: {file_type}",
                    "file_type": file_type,
                    "filename": filename
                }
            
            # Get file size
            if file_content:
                file_size = len(file_content)
            else:
                file_size = os.path.getsize(file_path)
            
            # Process the file
            processor = self.supported_types[file_type]
            result = processor(file_path, file_content)
            
            if result.get("success", False):
                result.update({
                    "file_type": file_type,
                    "filename": filename,
                    "file_size": file_size,
                    "supported": True
                })
            else:
                result.update({
                    "file_type": file_type,
                    "filename": filename,
                    "file_size": file_size,
                    "supported": True
                })
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing file {file_path}: {str(e)}")
            return {
                "success": False,
                "error": f"Error processing file: {str(e)}",
                "file_type": self.get_file_type(file_path),
                "filename": os.path.basename(file_path)
            }
    
    def _process_text_file(self, file_path: str, file_content: bytes = None) -> Dict[str, Any]:
        """Process text files (txt, md, rtf)"""
        try:
            if file_content:
                content = file_content
            else:
                with open(file_path, 'rb') as f:
                    content = f.read()
            
            # Detect encoding
            detected = chardet.detect(content)
            encoding = detected.get('encoding', 'utf-8')
            
            try:
                text = content.decode(encoding)
            except UnicodeDecodeError:
                # Fallback to utf-8 with error handling
                text = content.decode('utf-8', errors='ignore')
            
            return {
                "success": True,
                "text": text,
                "encoding": encoding,
                "confidence": detected.get('confidence', 0)
            }
            
        except Exception as e:
            return {"success": False, "error": f"Error processing text file: {str(e)}"}
    
    def _process_pdf_file(self, file_path: str, file_content: bytes = None) -> Dict[str, Any]:
        """Process PDF files"""
        if not PDF_AVAILABLE:
            return {"success": False, "error": "PyPDF2 not available"}
        
        try:
            if file_content:
                pdf_file = io.BytesIO(file_content)
            else:
                pdf_file = open(file_path, 'rb')
            
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            text = ""
            
            for page_num in range(len(pdf_reader.pages)):
                page = pdf_reader.pages[page_num]
                text += page.extract_text() + "\n"
            
            if not file_content:
                pdf_file.close()
            
            return {
                "success": True,
                "text": text,
                "page_count": len(pdf_reader.pages)
            }
            
        except Exception as e:
            return {"success": False, "error": f"Error processing PDF: {str(e)}"}
    
    def _process_docx_file(self, file_path: str, file_content: bytes = None) -> Dict[str, Any]:
        """Process DOCX files"""
        if not DOCX_AVAILABLE:
            return {"success": False, "error": "python-docx not available"}
        
        try:
            if file_content:
                doc = Document(io.BytesIO(file_content))
            else:
                doc = Document(file_path)
            
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            
            return {
                "success": True,
                "text": text,
                "paragraph_count": len(doc.paragraphs)
            }
            
        except Exception as e:
            return {"success": False, "error": f"Error processing DOCX: {str(e)}"}
    
    def _process_csv_file(self, file_path: str, file_content: bytes = None) -> Dict[str, Any]:
        """Process CSV files"""
        if not PANDAS_AVAILABLE:
            return {"success": False, "error": "pandas not available"}
        
        try:
            if file_content:
                csv_file = io.BytesIO(file_content)
            else:
                csv_file = file_path
            
            # Try to detect delimiter
            if file_content:
                sample = file_content[:1024].decode('utf-8', errors='ignore')
            else:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    sample = f.read(1024)
            
            # Common delimiters to try
            delimiters = [',', ';', '\t', '|']
            detected_delimiter = ','
            
            for delimiter in delimiters:
                if delimiter in sample:
                    detected_delimiter = delimiter
                    break
            
            # Read CSV
            df = pd.read_csv(csv_file, delimiter=detected_delimiter, encoding='utf-8', errors='ignore')
            
            # Convert to text representation
            text = f"CSV Data Summary:\n"
            text += f"Rows: {len(df)}, Columns: {len(df.columns)}\n\n"
            text += f"Column Names: {', '.join(df.columns.tolist())}\n\n"
            
            # Add first few rows as text
            text += "Sample Data:\n"
            text += df.head(10).to_string(index=False)
            
            if len(df) > 10:
                text += f"\n\n... and {len(df) - 10} more rows"
            
            return {
                "success": True,
                "text": text,
                "rows": len(df),
                "columns": len(df.columns),
                "column_names": df.columns.tolist(),
                "delimiter": detected_delimiter
            }
            
        except Exception as e:
            return {"success": False, "error": f"Error processing CSV: {str(e)}"}
    
    def _process_excel_file(self, file_path: str, file_content: bytes = None) -> Dict[str, Any]:
        """Process Excel files (xlsx, xls)"""
        if not PANDAS_AVAILABLE:
            return {"success": False, "error": "pandas not available"}
        
        try:
            if file_content:
                excel_file = io.BytesIO(file_content)
            else:
                excel_file = file_path
            
            # Read Excel file
            excel_data = pd.read_excel(excel_file, sheet_name=None, engine='openpyxl')
            
            text = "Excel Data Summary:\n\n"
            
            for sheet_name, df in excel_data.items():
                text += f"Sheet: {sheet_name}\n"
                text += f"Rows: {len(df)}, Columns: {len(df.columns)}\n"
                text += f"Column Names: {', '.join(df.columns.tolist())}\n\n"
                
                # Add sample data
                text += "Sample Data:\n"
                text += df.head(5).to_string(index=False)
                text += "\n\n"
            
            return {
                "success": True,
                "text": text,
                "sheets": list(excel_data.keys()),
                "total_sheets": len(excel_data)
            }
            
        except Exception as e:
            return {"success": False, "error": f"Error processing Excel: {str(e)}"}
    
    def _process_image_file(self, file_path: str, file_content: bytes = None) -> Dict[str, Any]:
        """Process image files with OCR"""
        if not IMAGE_AVAILABLE:
            return {"success": False, "error": "PIL/pytesseract not available"}
        
        try:
            if file_content:
                image = Image.open(io.BytesIO(file_content))
            else:
                image = Image.open(file_path)
            
            # Get image info
            width, height = image.size
            mode = image.mode
            format_name = image.format
            
            # Try OCR
            try:
                text = pytesseract.image_to_string(image)
                ocr_success = True
            except Exception as ocr_error:
                text = f"Image file: {os.path.basename(file_path)}\n"
                text += f"Dimensions: {width}x{height}\n"
                text += f"Format: {format_name}\n"
                text += f"Mode: {mode}\n"
                text += f"OCR failed: {str(ocr_error)}"
                ocr_success = False
            
            return {
                "success": True,
                "text": text,
                "width": width,
                "height": height,
                "format": format_name,
                "mode": mode,
                "ocr_success": ocr_success
            }
            
        except Exception as e:
            return {"success": False, "error": f"Error processing image: {str(e)}"}
    
    def _process_code_file(self, file_path: str, file_content: bytes = None) -> Dict[str, Any]:
        """Process code files"""
        try:
            if file_content:
                content = file_content
            else:
                with open(file_path, 'rb') as f:
                    content = f.read()
            
            # Detect encoding
            detected = chardet.detect(content)
            encoding = detected.get('encoding', 'utf-8')
            
            try:
                text = content.decode(encoding)
            except UnicodeDecodeError:
                text = content.decode('utf-8', errors='ignore')
            
            # Add metadata for code files
            lines = text.split('\n')
            line_count = len(lines)
            non_empty_lines = len([line for line in lines if line.strip()])
            
            # Try to detect language from file extension
            file_type = self.get_file_type(file_path)
            language_map = {
                'py': 'Python',
                'js': 'JavaScript',
                'ts': 'TypeScript',
                'html': 'HTML',
                'css': 'CSS',
                'json': 'JSON',
                'xml': 'XML',
                'yaml': 'YAML',
                'yml': 'YAML',
                'sql': 'SQL',
                'sh': 'Shell',
                'bash': 'Bash',
                'cpp': 'C++',
                'c': 'C',
                'java': 'Java',
                'php': 'PHP',
                'rb': 'Ruby',
                'go': 'Go',
                'rs': 'Rust',
                'swift': 'Swift',
                'kt': 'Kotlin',
                'scala': 'Scala',
                'r': 'R',
                'matlab': 'MATLAB',
                'm': 'MATLAB'
            }
            
            language = language_map.get(file_type, file_type.upper())
            
            # Add code metadata to text
            code_text = f"Code File: {os.path.basename(file_path)}\n"
            code_text += f"Language: {language}\n"
            code_text += f"Lines: {line_count} (non-empty: {non_empty_lines})\n"
            code_text += f"Encoding: {encoding}\n\n"
            code_text += "Code Content:\n"
            code_text += text
            
            return {
                "success": True,
                "text": code_text,
                "language": language,
                "line_count": line_count,
                "non_empty_lines": non_empty_lines,
                "encoding": encoding
            }
            
        except Exception as e:
            return {"success": False, "error": f"Error processing code file: {str(e)}"}

# Global instance
file_processor = EnhancedFileProcessor()
