import os
import asyncio
import httpx
import json
import tempfile
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path
import dropbox
from dropbox.exceptions import AuthError, ApiError
import PyPDF2
import docx
import openpyxl
from io import BytesIO
from config_database import config_db

class DropboxService:
    """
    Service for integrating with Dropbox API to scan, download, and index files.
    Provides authentication, file listing, content extraction, and automatic indexing.
    """
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DropboxService, cls).__new__(cls)
            cls._instance.dbx = None
            cls._instance.access_token = None
            cls._instance.initialized = False
            cls._instance._setup_dropbox()
            print("✅ Dropbox Service initialized")
        return cls._instance

    def _setup_dropbox(self):
        """Initialize Dropbox client with access token from database or environment"""
        try:
            # First try to get configuration from database
            config = config_db.get_dropbox_config()
            
            if config and config.get('access_token'):
                self.access_token = config['access_token']
                self.dbx = dropbox.Dropbox(self.access_token)
                # Test the connection
                account_info = self.dbx.users_get_current_account()
                self.initialized = True
                print(f"✅ Dropbox connected as: {account_info.name.display_name}")
                return
            
            # Fallback to environment variable
            self.access_token = os.getenv('DROPBOX_ACCESS_TOKEN')
            
            if self.access_token:
                self.dbx = dropbox.Dropbox(self.access_token)
                # Test the connection
                account_info = self.dbx.users_get_current_account()
                self.initialized = True
                print(f"✅ Dropbox connected as: {account_info.name.display_name}")
            else:
                print("⚠️ Dropbox not configured. Please set up Dropbox credentials in settings.")
                self.initialized = False
                
        except Exception as e:
            print(f"❌ Dropbox initialization failed: {e}")
            self.initialized = False

    def get_auth_url(self) -> Dict[str, str]:
        """Generate Dropbox OAuth authorization URL"""
        try:
            # Get configuration from database first
            config = config_db.get_dropbox_config()
            
            if config:
                app_key = config.get('app_key')
                redirect_uri = config.get('redirect_uri')
            else:
                # Fallback to environment variables
                app_key = os.getenv('DROPBOX_APP_KEY')
                redirect_uri = os.getenv('DROPBOX_REDIRECT_URI', 'http://localhost:8081/api/dropbox/callback')
            
            if not app_key:
                return {"error": "Dropbox app key not configured. Please set up Dropbox credentials in settings."}
            
            auth_url = f"https://www.dropbox.com/oauth2/authorize?client_id={app_key}&response_type=code&redirect_uri={redirect_uri}"
            
            return {
                "auth_url": auth_url,
                "app_key": app_key,
                "redirect_uri": redirect_uri,
                "status": "ready"
            }
        except Exception as e:
            return {"error": f"Failed to generate auth URL: {str(e)}"}

    async def exchange_code_for_token(self, code: str) -> Dict[str, Any]:
        """Exchange authorization code for access token"""
        try:
            # Get configuration from database first
            config = config_db.get_dropbox_config()
            
            if config:
                app_key = config.get('app_key')
                app_secret = config.get('app_secret')
                redirect_uri = config.get('redirect_uri')
            else:
                # Fallback to environment variables
                app_key = os.getenv('DROPBOX_APP_KEY')
                app_secret = os.getenv('DROPBOX_APP_SECRET')
                redirect_uri = os.getenv('DROPBOX_REDIRECT_URI', 'http://localhost:8081/api/dropbox/callback')
            
            if not app_key or not app_secret:
                return {"error": "Dropbox app credentials not configured. Please set up Dropbox credentials in settings."}
            
            # Exchange code for token
            token_url = "https://api.dropboxapi.com/oauth2/token"
            data = {
                "code": code,
                "grant_type": "authorization_code",
                "client_id": app_key,
                "client_secret": app_secret,
                "redirect_uri": redirect_uri
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(token_url, data=data)
                
                if response.status_code == 200:
                    token_data = response.json()
                    access_token = token_data.get("access_token")
                    
                    if access_token:
                        # Store the access token
                        self.access_token = access_token
                        self.dbx = dropbox.Dropbox(access_token)
                        
                        # Test the connection
                        account_info = self.dbx.users_get_current_account()
                        self.initialized = True
                        
                        # Save tokens to database
                        config_db.update_dropbox_tokens(
                            access_token=access_token,
                            account_name=account_info.name.display_name,
                            account_email=account_info.email
                        )
                        
                        return {
                            "status": "success",
                            "message": "Dropbox authorization successful",
                            "account_name": account_info.name.display_name,
                            "account_email": account_info.email
                        }
                    else:
                        return {"error": "No access token received from Dropbox"}
                else:
                    error_data = response.json() if response.headers.get("content-type", "").startswith("application/json") else {"error": response.text}
                    return {"error": f"Failed to exchange code for token: {error_data}"}
                    
        except Exception as e:
            return {"error": f"Error exchanging code for token: {str(e)}"}

    async def list_files(self, path: str = "", recursive: bool = True) -> List[Dict[str, Any]]:
        """List files in Dropbox folder"""
        if not self.initialized:
            return {"error": "Dropbox not initialized"}

        try:
            files = []
            
            # Convert root path "/" to empty string for Dropbox API
            api_path = "" if path == "/" else path
            
            if recursive:
                # List all files recursively
                result = self.dbx.files_list_folder(api_path, recursive=True)
                
                while True:
                    for entry in result.entries:
                        if isinstance(entry, dropbox.files.FileMetadata):
                            files.append({
                                "id": entry.id,
                                "name": entry.name,
                                "path": entry.path_display,
                                "size": entry.size,
                                "modified": entry.server_modified.isoformat() if entry.server_modified else None,
                                "content_hash": entry.content_hash,
                                "file_type": self._get_file_type(entry.name),
                                "source": "dropbox"
                            })
                    
                    if not result.has_more:
                        break
                    result = self.dbx.files_list_folder_continue(result.cursor)
            else:
                # List only direct children
                result = self.dbx.files_list_folder(api_path)
                for entry in result.entries:
                    if isinstance(entry, dropbox.files.FileMetadata):
                        files.append({
                            "id": entry.id,
                            "name": entry.name,
                            "path": entry.path_display,
                            "size": entry.size,
                            "modified": entry.server_modified.isoformat() if entry.server_modified else None,
                            "content_hash": entry.content_hash,
                            "file_type": self._get_file_type(entry.name),
                            "source": "dropbox"
                        })

            return files

        except Exception as e:
            return {"error": f"Failed to list files: {str(e)}"}

    async def download_file(self, file_path: str) -> Dict[str, Any]:
        """Download file content from Dropbox"""
        if not self.initialized:
            return {"error": "Dropbox not initialized"}

        try:
            # Download file metadata and content
            metadata, response = self.dbx.files_download(file_path)
            
            # Read content
            content = response.content
            
            return {
                "path": file_path,
                "name": metadata.name,
                "size": metadata.size,
                "content": content,
                "content_hash": metadata.content_hash,
                "modified": metadata.server_modified.isoformat() if metadata.server_modified else None,
                "file_type": self._get_file_type(metadata.name),
                "source": "dropbox"
            }

        except Exception as e:
            return {"error": f"Failed to download file: {str(e)}"}

    async def extract_text_content(self, file_data: Dict[str, Any]) -> str:
        """Extract text content from downloaded file"""
        try:
            content = file_data.get("content", b"")
            file_type = file_data.get("file_type", "").lower()
            file_name = file_data.get("name", "")

            if file_type == "pdf":
                return self._extract_pdf_text(content)
            elif file_type in ["docx", "doc"]:
                return self._extract_docx_text(content)
            elif file_type in ["xlsx", "xls"]:
                return self._extract_excel_text(content)
            elif file_type in ["txt", "md", "csv"]:
                return content.decode('utf-8', errors='ignore')
            else:
                # Try to decode as text for other file types
                try:
                    return content.decode('utf-8', errors='ignore')
                except:
                    return f"[Binary file: {file_name}]"

        except Exception as e:
            return f"[Error extracting content: {str(e)}]"

    def _extract_pdf_text(self, content: bytes) -> str:
        """Extract text from PDF content"""
        try:
            pdf_file = BytesIO(content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            text = ""
            
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            
            return text.strip()
        except Exception as e:
            return f"[PDF extraction error: {str(e)}]"

    def _extract_docx_text(self, content: bytes) -> str:
        """Extract text from DOCX content"""
        try:
            doc_file = BytesIO(content)
            doc = docx.Document(doc_file)
            text = ""
            
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            
            return text.strip()
        except Exception as e:
            return f"[DOCX extraction error: {str(e)}]"

    def _extract_excel_text(self, content: bytes) -> str:
        """Extract text from Excel content"""
        try:
            excel_file = BytesIO(content)
            workbook = openpyxl.load_workbook(excel_file)
            text = ""
            
            for sheet_name in workbook.sheetnames:
                sheet = workbook[sheet_name]
                text += f"Sheet: {sheet_name}\n"
                
                for row in sheet.iter_rows(values_only=True):
                    row_text = "\t".join([str(cell) if cell is not None else "" for cell in row])
                    if row_text.strip():
                        text += row_text + "\n"
                text += "\n"
            
            return text.strip()
        except Exception as e:
            return f"[Excel extraction error: {str(e)}]"

    def _get_file_type(self, filename: str) -> str:
        """Determine file type from filename"""
        ext = Path(filename).suffix.lower()
        type_mapping = {
            '.pdf': 'pdf',
            '.docx': 'docx',
            '.doc': 'doc',
            '.xlsx': 'xlsx',
            '.xls': 'xls',
            '.txt': 'txt',
            '.md': 'md',
            '.csv': 'csv',
            '.json': 'json',
            '.xml': 'xml',
            '.html': 'html',
            '.htm': 'html'
        }
        return type_mapping.get(ext, 'unknown')

    async def scan_and_index_files(self, path: str = "", max_files: int = 100) -> Dict[str, Any]:
        """Scan Dropbox files and prepare them for indexing"""
        if not self.initialized:
            return {"error": "Dropbox not initialized"}

        try:
            # List files
            files_result = await self.list_files(path, recursive=True)
            if "error" in files_result:
                return files_result

            files = files_result[:max_files]  # Limit number of files
            indexed_files = []
            errors = []

            for file_info in files:
                try:
                    # Download file
                    file_data = await self.download_file(file_info["path"])
                    if "error" in file_data:
                        errors.append(f"Failed to download {file_info['name']}: {file_data['error']}")
                        continue

                    # Extract text content
                    text_content = await self.extract_text_content(file_data)
                    
                    # Prepare for indexing
                    indexed_file = {
                        "id": file_info["id"],
                        "name": file_info["name"],
                        "path": file_info["path"],
                        "size": file_info["size"],
                        "modified": file_info["modified"],
                        "content_hash": file_info["content_hash"],
                        "file_type": file_info["file_type"],
                        "source": "dropbox",
                        "content": text_content,
                        "word_count": len(text_content.split()) if text_content else 0,
                        "indexed_at": datetime.now().isoformat()
                    }
                    
                    indexed_files.append(indexed_file)

                except Exception as e:
                    errors.append(f"Error processing {file_info['name']}: {str(e)}")

            return {
                "total_files": len(files),
                "indexed_files": len(indexed_files),
                "errors": errors,
                "files": indexed_files,
                "scan_timestamp": datetime.now().isoformat()
            }

        except Exception as e:
            return {"error": f"Failed to scan and index files: {str(e)}"}

    def get_service_status(self) -> Dict[str, Any]:
        """Returns the current status of the Dropbox service"""
        return {
            "service": "Dropbox Integration",
            "status": "available" if self.initialized else "unavailable",
            "connected": self.initialized,
            "features": [
                "File listing",
                "File download", 
                "Content extraction",
                "Automatic indexing",
                "OAuth authentication"
            ],
            "supported_formats": [
                "PDF", "DOCX", "XLSX", "TXT", "MD", "CSV", "JSON", "XML", "HTML"
            ],
            "initialized": self.initialized,
            "timestamp": datetime.now().isoformat()
        }

dropbox_service = DropboxService()
