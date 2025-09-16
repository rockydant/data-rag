"""
Dropbox integration endpoints
"""
import logging
import asyncio
from fastapi import APIRouter
from typing import Dict, Any
from datetime import datetime

from dropbox_service import dropbox_service

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api/dropbox", tags=["dropbox"])

# Import progress tracker from system module
from .system import progress_tracker_global

# Service availability flags
DROPBOX_AVAILABLE = True

@router.get("/auth-url")
async def get_dropbox_auth_url():
    """Get Dropbox OAuth authorization URL"""
    try:
        if not DROPBOX_AVAILABLE:
            return {"error": "Dropbox service not available"}
        
        auth_url = dropbox_service.get_auth_url()
        return {
            "success": True,
            "auth_url": auth_url
        }
        
    except Exception as e:
        logger.error(f"Error getting Dropbox auth URL: {e}")
        return {"error": f"Failed to get auth URL: {str(e)}"}

@router.get("/status")
async def get_dropbox_status():
    """Get Dropbox connection status"""
    try:
        if not DROPBOX_AVAILABLE:
            return {"error": "Dropbox service not available"}
        
        status = dropbox_service.get_service_status()
        return {
            "success": True,
            "status": status
        }
        
    except Exception as e:
        logger.error(f"Error getting Dropbox status: {e}")
        return {"error": f"Failed to get status: {str(e)}"}

@router.get("/callback")
async def dropbox_oauth_callback(code: str = None, error: str = None):
    """Handle Dropbox OAuth callback"""
    try:
        if error:
            return {"error": f"OAuth error: {error}"}
        
        if not code:
            return {"error": "No authorization code provided"}
        
        if not DROPBOX_AVAILABLE:
            return {"error": "Dropbox service not available"}
        
        # Exchange code for access token
        result = await dropbox_service.exchange_code_for_token(code)
        success = result.get("success", False)
        
        if success:
            return {
                "success": True,
                "message": "Dropbox connected successfully"
            }
        else:
            return {"error": "Failed to connect to Dropbox"}
            
    except Exception as e:
        logger.error(f"Error handling Dropbox OAuth callback: {e}")
        return {"error": f"OAuth callback failed: {str(e)}"}

@router.post("/list-files")
async def list_dropbox_files(request: dict):
    """List files in Dropbox folder"""
    try:
        if not DROPBOX_AVAILABLE:
            return {"error": "Dropbox service not available"}
        
        folder_path = request.get("folder_path", "/")
        max_files = request.get("max_files", 100)
        
        files = await dropbox_service.list_files(folder_path, max_files)
        
        return {
            "success": True,
            "files": files,
            "folder_path": folder_path,
            "count": len(files)
        }
        
    except Exception as e:
        logger.error(f"Error listing Dropbox files: {e}")
        return {"error": f"Failed to list files: {str(e)}"}

@router.post("/download-file")
async def download_dropbox_file(request: dict):
    """Download a specific file from Dropbox"""
    try:
        if not DROPBOX_AVAILABLE:
            return {"error": "Dropbox service not available"}
        
        file_path = request.get("file_path")
        if not file_path:
            return {"error": "File path is required"}
        
        file_data = await dropbox_service.download_file(file_path)
        
        return {
            "success": True,
            "file_data": file_data,
            "file_path": file_path
        }
        
    except Exception as e:
        logger.error(f"Error downloading Dropbox file: {e}")
        return {"error": f"Failed to download file: {str(e)}"}

@router.post("/scan-and-index")
async def scan_and_index_dropbox_files(request: dict):
    """Scan Dropbox files and prepare for indexing"""
    try:
        if not DROPBOX_AVAILABLE:
            return {"error": "Dropbox service not available"}
        
        folder_path = request.get("folder_path", "/")
        max_files = request.get("max_files", 100)
        
        # Scan files
        scan_result = await dropbox_service.scan_and_index_files(folder_path, max_files)
        
        return {
            "success": True,
            "scan_result": scan_result,
            "folder_path": folder_path,
            "max_files": max_files
        }
        
    except Exception as e:
        logger.error(f"Error scanning Dropbox files: {e}")
        return {"error": f"Failed to scan files: {str(e)}"}

@router.post("/index-to-elasticsearch")
async def index_dropbox_files_to_elasticsearch(request: dict):
    """Index Dropbox files to Elasticsearch"""
    try:
        if not DROPBOX_AVAILABLE:
            return {"error": "Dropbox service not available"}
        
        file_paths = request.get("file_paths", [])
        
        if not file_paths:
            return {"error": "No file paths provided"}
        
        # Index files
        result = await dropbox_service.index_files_to_elasticsearch_batch("/", 100)
        
        return {
            "success": True,
            "result": result,
            "indexed_count": len(file_paths)
        }
        
    except Exception as e:
        logger.error(f"Error indexing Dropbox files: {e}")
        return {"error": f"Failed to index files: {str(e)}"}

@router.post("/index-single-file")
async def index_single_dropbox_file(request: dict):
    """Index a single Dropbox file"""
    try:
        if not DROPBOX_AVAILABLE:
            return {"error": "Dropbox service not available"}
        
        file_path = request.get("file_path")
        if not file_path:
            return {"error": "File path is required"}
        
        # Process and index the single file
        result = await dropbox_service._process_single_file_by_path(file_path)
        
        if result:
            # Index to Elasticsearch
            index_result = await dropbox_service._index_single_file_async(result)
            
            if index_result.get("success"):
                return {
                    "success": True,
                    "message": f"Successfully indexed {result['name']}",
                    "file_name": result['name'],
                    "file_path": file_path,
                    "file_size": result.get('size', 0),
                    "word_count": result.get('word_count', 0),
                    "file_type": result.get('file_type', 'unknown')
                }
            else:
                return {"error": f"Failed to index file: {index_result.get('error', 'Unknown error')}"}
        else:
            return {"error": f"Failed to process file: {file_path}"}
        
    except Exception as e:
        logger.error(f"Error indexing single Dropbox file: {e}")
        return {"error": f"Failed to index file: {str(e)}"}

@router.post("/check-indexed-files")
async def check_dropbox_indexed_files(request: dict):
    """Check which Dropbox files are already indexed"""
    try:
        if not DROPBOX_AVAILABLE:
            return {"error": "Dropbox service not available"}
        
        file_paths = request.get("file_paths", [])
        if not file_paths:
            return {"error": "File paths are required"}
        
        # Query Elasticsearch for indexed Dropbox files
        from elasticsearch import Elasticsearch
        es = Elasticsearch(['http://rag-elasticsearch:9200'])
        
        indexed_files = set()
        
        # Search for files with source="dropbox" and matching paths
        for file_path in file_paths:
            try:
                # Create a query to find documents with matching path
                query = {
                    "query": {
                        "bool": {
                            "must": [
                                {"term": {"source": "dropbox"}},
                                {"term": {"path.keyword": file_path}}
                            ]
                        }
                    },
                    "_source": ["path", "title"]
                }
                
                response = es.search(index="documents", body=query, size=1)
                
                if response['hits']['total']['value'] > 0:
                    indexed_files.add(file_path)
                    
            except Exception as e:
                logger.warning(f"Error checking indexed status for {file_path}: {e}")
                continue
        
        return {
            "success": True,
            "indexed_files": list(indexed_files),
            "total_checked": len(file_paths),
            "total_indexed": len(indexed_files)
        }
        
    except Exception as e:
        logger.error(f"Error checking indexed files: {e}")
        return {"error": f"Failed to check indexed files: {str(e)}"}

@router.post("/index-batch")
async def index_dropbox_batch(request: dict):
    """Index a specific batch of Dropbox files with progress tracking"""
    if not DROPBOX_AVAILABLE:
        return {"error": "Dropbox service not available"}
    
    try:
        file_paths = request.get("file_paths", [])
        batch_id = request.get("batch_id", 0)
        session_id = request.get("session_id", f"batch_{batch_id}")
        
        # Initialize progress tracking
        progress_tracker_global[session_id] = {
            "session_id": session_id,
            "status": "starting",
            "message": "Starting batch indexing...",
            "overall_progress": 0,
            "processed_items": 0,
            "total_items": len(file_paths),
            "timestamp": datetime.now().isoformat()
        }
        
        # Start indexing in background
        asyncio.create_task(index_batch_with_progress(file_paths, batch_id, session_id))
        
        return {
            "message": f"Batch {batch_id} started with {len(file_paths)} files",
            "session_id": session_id,
            "status": "started"
        }
        
    except Exception as e:
        return {"error": f"Error starting batch indexing: {str(e)}"}

async def index_batch_with_progress(file_paths: list, batch_id: int, session_id: str):
    """Index batch files with progress updates"""
    try:
        total_files = len(file_paths)
        indexed_count = 0
        errors = []
        
        # Update progress - starting
        progress_tracker_global[session_id] = {
            "session_id": session_id,
            "status": "processing",
            "message": f"Processing {total_files} files...",
            "overall_progress": 0,
            "processed_items": 0,
            "total_items": total_files,
            "timestamp": datetime.now().isoformat()
        }
        
        # Process files one by one
        for i, file_path in enumerate(file_paths):
            try:
                # Update progress
                progress = (i / total_files) * 100
                progress_tracker_global[session_id] = {
                    "session_id": session_id,
                    "status": "processing",
                    "message": f"Processing file {i+1}/{total_files}: {file_path.split('/')[-1]}",
                    "overall_progress": progress,
                    "processed_items": i,
                    "total_items": total_files,
                    "current_file": file_path.split('/')[-1],
                    "timestamp": datetime.now().isoformat()
                }
                
                # Process single file
                result = await dropbox_service._process_single_file_by_path(file_path)
                if result:
                    indexed_count += 1
                else:
                    errors.append(f"Failed to process {file_path}")
                
                # Small delay to allow progress updates
                await asyncio.sleep(0.1)
                
            except Exception as e:
                errors.append(f"Error processing {file_path}: {str(e)}")
        
        # Update final progress
        progress_tracker_global[session_id] = {
            "session_id": session_id,
            "status": "completed",
            "message": f"Batch {batch_id} completed: {indexed_count} files indexed, {len(errors)} errors",
            "overall_progress": 100,
            "processed_items": total_files,
            "total_items": total_files,
            "indexed_files": indexed_count,
            "errors": errors,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        # Update error progress
        progress_tracker_global[session_id] = {
            "session_id": session_id,
            "status": "error",
            "message": f"Batch {batch_id} failed: {str(e)}",
            "overall_progress": 0,
            "processed_items": 0,
            "total_items": len(file_paths),
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

@router.get("/config")
async def get_dropbox_config():
    """Get Dropbox configuration"""
    try:
        if not DROPBOX_AVAILABLE:
            return {"error": "Dropbox service not available"}
        
        config = await dropbox_service.get_config()
        return {
            "success": True,
            "config": config
        }
        
    except Exception as e:
        logger.error(f"Error getting Dropbox config: {e}")
        return {"error": f"Failed to get config: {str(e)}"}

@router.post("/config")
async def save_dropbox_config(request: dict):
    """Save Dropbox configuration"""
    try:
        if not DROPBOX_AVAILABLE:
            return {"error": "Dropbox service not available"}
        
        config = request.get("config", {})
        success = await dropbox_service.save_config(config)
        
        if success:
            return {
                "success": True,
                "message": "Dropbox configuration saved successfully"
            }
        else:
            return {"error": "Failed to save configuration"}
            
    except Exception as e:
        logger.error(f"Error saving Dropbox config: {e}")
        return {"error": f"Failed to save config: {str(e)}"}

@router.delete("/config")
async def delete_dropbox_config():
    """Delete Dropbox configuration"""
    try:
        if not DROPBOX_AVAILABLE:
            return {"error": "Dropbox service not available"}
        
        success = await dropbox_service.delete_config()
        
        if success:
            return {
                "success": True,
                "message": "Dropbox configuration deleted successfully"
            }
        else:
            return {"error": "Failed to delete configuration"}
            
    except Exception as e:
        logger.error(f"Error deleting Dropbox config: {e}")
        return {"error": f"Failed to delete config: {str(e)}"}
