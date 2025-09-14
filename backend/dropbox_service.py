import os
import asyncio
import httpx
import json
import tempfile
import hashlib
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

# Import Elasticsearch client
try:
    from elasticsearch import Elasticsearch
    es = Elasticsearch(['http://rag-elasticsearch:9200'])
except ImportError:
    es = None

# Import WebSocket progress tracking
try:
    from websocket_hub import ProgressTracker
    WEBSOCKET_AVAILABLE = True
except ImportError:
    WEBSOCKET_AVAILABLE = False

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
            # Check if it's a token expiration error
            if "expired_access_token" in str(e) or "invalid_access_token" in str(e):
                print("🔄 Access token expired, attempting to refresh...")
                if self._refresh_access_token():
                    print("✅ Token refreshed successfully")
                    return
            self.initialized = False

    def _refresh_access_token(self) -> bool:
        """Refresh the Dropbox access token using refresh token"""
        try:
            # Get configuration from database
            config = config_db.get_dropbox_config()
            if not config or not config.get('refresh_token'):
                print("❌ No refresh token available")
                return False
            
            refresh_token = config['refresh_token']
            app_key = config.get('app_key') or os.getenv('DROPBOX_APP_KEY')
            app_secret = config.get('app_secret') or os.getenv('DROPBOX_APP_SECRET')
            
            if not app_key or not app_secret:
                print("❌ App key or secret not available for token refresh")
                return False
            
            # Create OAuth2FlowNoRedirect for token refresh
            from dropbox.oauth import OAuth2FlowNoRedirect
            oauth_flow = OAuth2FlowNoRedirect(app_key, app_secret)
            
            # Refresh the token
            oauth_result = oauth_flow.refresh_access_token(refresh_token)
            
            # Update the access token
            self.access_token = oauth_result.access_token
            self.dbx = dropbox.Dropbox(self.access_token)
            
            # Test the connection
            account_info = self.dbx.users_get_current_account()
            
            # Save the new token to database
            config_db.update_dropbox_tokens(
                self.access_token,
                oauth_result.refresh_token,
                account_info.name.display_name,
                account_info.email,
                account_info.account_id
            )
            
            self.initialized = True
            print(f"✅ Token refreshed successfully for: {account_info.name.display_name}")
            return True
            
        except Exception as e:
            print(f"❌ Token refresh failed: {e}")
            return False

    def _handle_token_error(self, error: Exception) -> bool:
        """Handle token-related errors and attempt refresh"""
        error_str = str(error)
        if "expired_access_token" in error_str or "invalid_access_token" in error_str:
            print("🔄 Token expired during API call, attempting refresh...")
            if self._refresh_access_token():
                print("✅ Token refreshed, retrying operation...")
                return True
            else:
                print("❌ Token refresh failed, re-authentication required")
                return False
        return False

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
                    refresh_token = token_data.get("refresh_token", "")
                    
                    if access_token:
                        # Store the access token
                        self.access_token = access_token
                        self.refresh_token = refresh_token
                        self.dbx = dropbox.Dropbox(access_token)
                        
                        # Test the connection
                        account_info = self.dbx.users_get_current_account()
                        self.initialized = True
                        
                        # Save tokens to database
                        config_db.update_dropbox_tokens(
                            access_token=access_token,
                            refresh_token=refresh_token,
                            account_name=account_info.name.display_name,
                            account_email=account_info.email,
                            account_id=account_info.account_id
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

    async def list_shared_folders(self) -> Dict[str, Any]:
        """List shared folders that the user has access to"""
        if not self.initialized:
            return {"error": "Dropbox not initialized"}
        
        try:
            # List shared folders
            result = self.dbx.sharing_list_folders()
            print(f"Debug: sharing_list_folders result: {result}")
            print(f"Debug: result type: {type(result)}")
            print(f"Debug: result.entries: {result.entries if hasattr(result, 'entries') else 'No entries attribute'}")
            
            shared_folders = []
            
            # Check if result has entries and it's not None
            if hasattr(result, 'entries') and result.entries is not None:
                for folder in result.entries:
                    shared_folders.append({
                        "id": folder.shared_folder_id,
                        "name": folder.name,
                        "path": folder.path_lower,
                        "type": "shared_folder",
                        "access_type": folder.access_type._value_ if hasattr(folder.access_type, '_value_') else str(folder.access_type),
                        "is_team_folder": folder.is_team_folder if hasattr(folder, 'is_team_folder') else False,
                        "owner_display_names": [owner.display_name for owner in folder.owner_display_names] if hasattr(folder, 'owner_display_names') and folder.owner_display_names is not None and folder.owner_display_names != 'NOT_SET' else []
                    })
            else:
                print("Debug: No shared folders found or entries is None")
            
            return {"shared_folders": shared_folders, "total": len(shared_folders)}
            
        except Exception as e:
            print(f"Debug: Exception caught in list_shared_folders: {e}")
            print(f"Debug: Exception type: {type(e)}")
            
            # Try to handle token errors
            if self._handle_token_error(e):
                try:
                    # Retry the operation with refreshed token
                    result = self.dbx.sharing_list_folders()
                    print(f"Debug: Retry - sharing_list_folders result: {result}")
                    
                    shared_folders = []
                    
                    # Check if result has entries and it's not None
                    if hasattr(result, 'entries') and result.entries is not None:
                        for folder in result.entries:
                            shared_folders.append({
                                "id": folder.shared_folder_id,
                                "name": folder.name,
                                "path": folder.path_lower,
                                "type": "shared_folder",
                                "access_type": folder.access_type._value_ if hasattr(folder.access_type, '_value_') else str(folder.access_type),
                                "is_team_folder": folder.is_team_folder if hasattr(folder, 'is_team_folder') else False,
                                "owner_display_names": [owner.display_name for owner in folder.owner_display_names] if hasattr(folder, 'owner_display_names') and folder.owner_display_names is not None and folder.owner_display_names != 'NOT_SET' else []
                            })
                    else:
                        print("Debug: Retry - No shared folders found or entries is None")
                    
                    return {"shared_folders": shared_folders, "total": len(shared_folders)}
                except Exception as retry_error:
                    print(f"Debug: Retry error: {retry_error}")
                    return {"error": f"Error listing shared folders after token refresh: {str(retry_error)}"}
            else:
                print(f"Debug: Not a token error, returning original error: {e}")
                return {"error": f"Error listing shared folders: {str(e)}"}

    async def list_shared_folder_files(self, shared_folder_id: str, path: str = "/") -> Dict[str, Any]:
        """List files in a specific shared folder"""
        if not self.initialized:
            return {"error": "Dropbox not initialized"}
        
        try:
            # First, we need to get the shared folder metadata to get the actual path
            # The shared_folder_id alone is not sufficient for files_list_folder
            shared_folders_result = self.dbx.sharing_list_folders()
            
            # Find the shared folder with the matching ID
            target_folder = None
            if hasattr(shared_folders_result, 'entries') and shared_folders_result.entries:
                for folder in shared_folders_result.entries:
                    if folder.shared_folder_id == shared_folder_id:
                        target_folder = folder
                        break
            
            if not target_folder:
                return {"error": f"Shared folder with ID {shared_folder_id} not found"}
            
            # For shared folders, we need to use the correct path structure
            # Let's try using the path_lower field if available, or construct a proper path
            print(f"Debug: Shared folder metadata:")
            print(f"Debug: - name: {target_folder.name}")
            print(f"Debug: - path_lower: {getattr(target_folder, 'path_lower', 'NOT_SET')}")
            print(f"Debug: - parent_folder_name: {getattr(target_folder, 'parent_folder_name', 'NOT_SET')}")
            print(f"Debug: - parent_shared_folder_id: {getattr(target_folder, 'parent_shared_folder_id', 'NOT_SET')}")
            
            # Shared folders in Dropbox cannot be accessed using the standard files_list_folder API
            # This is a fundamental limitation of how shared folders work in Dropbox
            # Instead, we'll return a helpful message explaining this limitation
            
            print(f"Debug: Shared folder '{target_folder.name}' cannot be accessed via files_list_folder API")
            print(f"Debug: This is a known limitation of Dropbox shared folders")
            
            # Return a helpful response explaining the limitation
            return {
                "error": "Shared folder files cannot be browsed directly",
                "message": f"Shared folder '{target_folder.name}' cannot be accessed through the standard file listing API. This is a known limitation of Dropbox shared folders.",
                "suggestion": "You can still index this shared folder for search by using the 'Index Files' functionality.",
                "shared_folder_info": {
                    "id": target_folder.shared_folder_id,
                    "name": target_folder.name,
                    "parent_folder_name": getattr(target_folder, 'parent_folder_name', None),
                    "access_type": getattr(target_folder, 'access_type', None)
                }
            }
            
            files = []
            for entry in result.entries:
                if isinstance(entry, dropbox.files.FileMetadata):
                    files.append({
                        "id": entry.id,
                        "name": entry.name,
                        "path": entry.path_display,
                        "size": entry.size,
                        "modified": entry.server_modified.isoformat() if entry.server_modified else None,
                        "file_type": self._get_file_type(entry.name),
                        "shared_folder_id": shared_folder_id,
                        "source": "dropbox_shared"
                    })
                elif isinstance(entry, dropbox.files.FolderMetadata):
                    files.append({
                        "id": entry.id,
                        "name": entry.name,
                        "path": entry.path_display,
                        "type": "folder",
                        "modified": entry.server_modified.isoformat() if entry.server_modified else None,
                        "shared_folder_id": shared_folder_id,
                        "source": "dropbox_shared"
                    })
            
            return {"files": files, "total": len(files), "shared_folder_id": shared_folder_id}
            
        except Exception as e:
            return {"error": f"Error listing shared folder files: {str(e)}"}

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

    async def index_files_to_elasticsearch_batch(self, folder_path: str = "/", max_files: int = 100, 
                                                batch_size: int = 10, file_types: list = None) -> Dict[str, Any]:
        """Index Dropbox files to Elasticsearch with batch processing and file filtering"""
        if not self.initialized:
            return {"error": "Dropbox not initialized"}
        
        if file_types is None:
            file_types = ["pdf", "docx", "txt", "md", "html", "csv", "json", "xml"]
        
        try:
            # First scan and index files
            scan_result = await self.scan_and_index_files(folder_path, max_files)
            if "error" in scan_result:
                return scan_result
            
            # Filter files by supported types
            all_files = scan_result.get("files", [])
            filtered_files = [f for f in all_files if f.get("file_type", "").lower() in file_types]
            
            # Process in batches
            total_batches = (len(filtered_files) + batch_size - 1) // batch_size
            indexed_count = 0
            errors = []
            
            for batch_num in range(total_batches):
                start_idx = batch_num * batch_size
                end_idx = min(start_idx + batch_size, len(filtered_files))
                batch_files = filtered_files[start_idx:end_idx]
                
                # Process batch
                batch_result = await self._process_batch_async(batch_files, batch_num + 1)
                indexed_count += batch_result["indexed"]
                errors.extend(batch_result["errors"])
                
                # Add delay between batches to prevent system overload
                if batch_num < total_batches - 1:
                    await asyncio.sleep(1)  # 1 second delay between batches
            
            return {
                "message": f"Successfully indexed {indexed_count} files from Dropbox in {total_batches} batches",
                "total_files": len(all_files),
                "filtered_files": len(filtered_files),
                "indexed_files": indexed_count,
                "total_batches": total_batches,
                "batch_size": batch_size,
                "supported_types": file_types,
                "errors": errors,
                "scan_errors": scan_result.get("errors", []),
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            return {"error": f"Error in batch indexing: {str(e)}"}

    async def index_files_to_elasticsearch_batch_with_progress(self, folder_path: str = "/", max_files: int = 100, 
                                                              batch_size: int = 10, file_types: list = None, 
                                                              session_id: str = None) -> Dict[str, Any]:
        """Index Dropbox files to Elasticsearch with real-time progress tracking"""
        if not self.initialized:
            return {"error": "Dropbox not initialized"}
        
        if file_types is None:
            file_types = ["pdf", "docx", "txt", "md", "html", "csv", "json", "xml"]
        
        # Initialize progress tracker if WebSocket is available
        progress_tracker = None
        if WEBSOCKET_AVAILABLE and session_id:
            progress_tracker = ProgressTracker(session_id, "dropbox_indexing")
        
        try:
            # First scan and index files
            if progress_tracker:
                await progress_tracker.update_overall_progress(0, 0, "Scanning Dropbox files...")
            
            scan_result = await self.scan_and_index_files(folder_path, max_files)
            if "error" in scan_result:
                if progress_tracker:
                    await progress_tracker.add_error(scan_result["error"])
                    await progress_tracker.complete(False, "Scanning failed")
                return scan_result
            
            # Filter files by supported types
            all_files = scan_result.get("files", [])
            filtered_files = [f for f in all_files if f.get("file_type", "").lower() in file_types]
            
            if progress_tracker:
                await progress_tracker.update_overall_progress(0, len(filtered_files), 
                    f"Found {len(filtered_files)} supported files out of {len(all_files)} total files")
            
            # Process in batches
            total_batches = (len(filtered_files) + batch_size - 1) // batch_size
            indexed_count = 0
            errors = []
            
            for batch_num in range(total_batches):
                start_idx = batch_num * batch_size
                end_idx = min(start_idx + batch_size, len(filtered_files))
                batch_files = filtered_files[start_idx:end_idx]
                
                if progress_tracker:
                    await progress_tracker.update_batch_progress(
                        batch_num + 1, total_batches, 0, 
                        f"Processing batch {batch_num + 1}/{total_batches} ({len(batch_files)} files)..."
                    )
                
                # Process batch with progress updates
                batch_result = await self._process_batch_async_with_progress(
                    batch_files, batch_num + 1, progress_tracker
                )
                indexed_count += batch_result["indexed"]
                errors.extend(batch_result["errors"])
                
                # Update overall progress
                if progress_tracker:
                    await progress_tracker.update_overall_progress(
                        end_idx, len(filtered_files),
                        f"Completed batch {batch_num + 1}/{total_batches}"
                    )
                
                # Add delay between batches to prevent system overload
                if batch_num < total_batches - 1:
                    if progress_tracker:
                        await progress_tracker.update_overall_progress(
                            end_idx, len(filtered_files),
                            f"Batch {batch_num + 1} completed. Preparing next batch..."
                        )
                    await asyncio.sleep(1)  # 1 second delay between batches
            
            # Complete the operation
            if progress_tracker:
                await progress_tracker.complete(
                    len(errors) == 0, 
                    f"Indexing completed: {indexed_count} files indexed, {len(errors)} errors"
                )
            
            return {
                "message": f"Successfully indexed {indexed_count} files from Dropbox in {total_batches} batches",
                "total_files": len(all_files),
                "filtered_files": len(filtered_files),
                "indexed_files": indexed_count,
                "total_batches": total_batches,
                "batch_size": batch_size,
                "supported_types": file_types,
                "errors": errors,
                "scan_errors": scan_result.get("errors", []),
                "session_id": session_id,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            if progress_tracker:
                await progress_tracker.add_error(f"Batch indexing failed: {str(e)}")
                await progress_tracker.complete(False, "Indexing failed with error")
            return {"error": f"Error in batch indexing: {str(e)}"}

    async def _process_batch_async_with_progress(self, batch_files: list, batch_num: int, 
                                                progress_tracker: ProgressTracker = None) -> Dict[str, Any]:
        """Process a batch of files asynchronously with progress updates"""
        indexed_count = 0
        errors = []
        
        # Process files in parallel within the batch
        tasks = []
        for i, file_data in enumerate(batch_files):
            task = self._index_single_file_async_with_progress(
                file_data, i, len(batch_files), progress_tracker
            )
            tasks.append(task)
        
        # Wait for all files in the batch to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                error_msg = f"Error indexing {batch_files[i]['name']}: {str(result)}"
                errors.append(error_msg)
                if progress_tracker:
                    await progress_tracker.add_error(error_msg, batch_files[i]['name'])
            elif result.get("success"):
                indexed_count += 1
            else:
                error_msg = f"Failed to index {batch_files[i]['name']}: {result.get('error', 'Unknown error')}"
                errors.append(error_msg)
                if progress_tracker:
                    await progress_tracker.add_error(error_msg, batch_files[i]['name'])
        
        return {
            "batch_num": batch_num,
            "indexed": indexed_count,
            "errors": errors
        }

    async def _index_single_file_async_with_progress(self, file_data: dict, file_index: int, 
                                                   total_files: int, progress_tracker: ProgressTracker = None) -> Dict[str, Any]:
        """Index a single file to Elasticsearch asynchronously with progress updates"""
        try:
            if progress_tracker:
                await progress_tracker.update_file_progress(
                    file_data['name'], "Processing", (file_index / total_files) * 100
                )
            
            if not es:
                return {"success": False, "error": "Elasticsearch client not available"}
            
            # Prepare document for Elasticsearch
            doc = {
                "id": file_data["id"],
                "title": file_data["name"],
                "content": file_data["content"],
                "source": "dropbox",
                "file_type": file_data["file_type"],
                "path": file_data["path"],
                "size": file_data["size"],
                "modified": file_data["modified"],
                "content_hash": file_data["content_hash"],
                "word_count": file_data["word_count"],
                "indexed_at": file_data["indexed_at"]
            }
            
            # Index to Elasticsearch
            es.index(index="documents", id=f"dropbox_{file_data['id']}", body=doc)
            
            if progress_tracker:
                await progress_tracker.update_file_progress(
                    file_data['name'], "Completed", 100
                )
            
            return {"success": True, "file_id": file_data["id"]}
            
        except Exception as e:
            if progress_tracker:
                await progress_tracker.update_file_progress(
                    file_data['name'], "Failed", 0
                )
            return {"success": False, "error": str(e)}

    async def _process_batch_async(self, batch_files: list, batch_num: int) -> Dict[str, Any]:
        """Process a batch of files asynchronously"""
        indexed_count = 0
        errors = []
        
        # Process files in parallel within the batch
        tasks = []
        for file_data in batch_files:
            task = self._index_single_file_async(file_data)
            tasks.append(task)
        
        # Wait for all files in the batch to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                errors.append(f"Error indexing {batch_files[i]['name']}: {str(result)}")
            elif result.get("success"):
                indexed_count += 1
            else:
                errors.append(f"Failed to index {batch_files[i]['name']}: {result.get('error', 'Unknown error')}")
        
        return {
            "batch_num": batch_num,
            "indexed": indexed_count,
            "errors": errors
        }

    async def _index_single_file_async(self, file_data: dict) -> Dict[str, Any]:
        """Index a single file to Elasticsearch asynchronously"""
        try:
            if not es:
                return {"success": False, "error": "Elasticsearch client not available"}
            
            # Prepare document for Elasticsearch
            doc = {
                "id": file_data["id"],
                "title": file_data["name"],
                "content": file_data["content"],
                "source": "dropbox",
                "file_type": file_data["file_type"],
                "path": file_data["path"],
                "size": file_data["size"],
                "modified": file_data["modified"],
                "content_hash": file_data["content_hash"],
                "word_count": file_data["word_count"],
                "indexed_at": file_data["indexed_at"]
            }
            
            # Index to Elasticsearch
            es.index(index="documents", id=f"dropbox_{file_data['id']}", body=doc)
            return {"success": True, "file_id": file_data["id"]}
            
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def index_batch_files(self, file_paths: list, batch_id: int) -> Dict[str, Any]:
        """Index a specific batch of files by their paths"""
        if not self.initialized:
            return {"error": "Dropbox not initialized"}
        
        try:
            indexed_count = 0
            errors = []
            
            for file_path in file_paths:
                try:
                    # Download and process the file
                    file_data = await self._process_single_file_by_path(file_path)
                    if file_data:
                        # Index to Elasticsearch
                        result = await self._index_single_file_async(file_data)
                        if result.get("success"):
                            indexed_count += 1
                        else:
                            errors.append(f"Failed to index {file_path}: {result.get('error')}")
                    else:
                        errors.append(f"Failed to process file: {file_path}")
                        
                except Exception as e:
                    errors.append(f"Error processing {file_path}: {str(e)}")
            
            return {
                "message": f"Batch {batch_id} completed: {indexed_count} files indexed",
                "batch_id": batch_id,
                "indexed_files": indexed_count,
                "total_files": len(file_paths),
                "errors": errors,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            return {"error": f"Error processing batch {batch_id}: {str(e)}"}

    async def _process_single_file_by_path(self, file_path: str) -> Dict[str, Any]:
        """Process a single file by its path"""
        try:
            # Download file content
            file_content = await self.download_file_content(file_path)
            if not file_content:
                return None
            
            # Extract text content
            text_content = await self.extract_text_content(file_content, file_path)
            
            # Create file data structure
            file_data = {
                "id": hashlib.md5(file_path.encode()).hexdigest(),
                "name": os.path.basename(file_path),
                "path": file_path,
                "content": text_content,
                "file_type": os.path.splitext(file_path)[1][1:].lower(),
                "size": len(file_content),
                "modified": datetime.now().isoformat(),
                "content_hash": hashlib.md5(file_content).hexdigest(),
                "word_count": len(text_content.split()) if text_content else 0,
                "indexed_at": datetime.now().isoformat()
            }
            
            return file_data
            
        except Exception as e:
            print(f"Error processing file {file_path}: {str(e)}")
            return None

dropbox_service = DropboxService()
