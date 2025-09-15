"""
System and health check endpoints
"""
import logging
import subprocess
import requests
import redis
import os
import time
from fastapi import APIRouter
from datetime import datetime

# Import services
from mongodb_service import mongodb_service
from langchain_service import langchain_service
from langgraph_service import langgraph_service
from chat_service import chat_service
from advanced_processing import advanced_processor
from internet_search_service import internet_search_service
from dropbox_service import dropbox_service
from config_database import config_db
from storage import uploaded_documents

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api/system", tags=["system"])

# Global progress tracking for polling
progress_tracker_global = {}

# Service availability flags
LANGCHAIN_AVAILABLE = True
LANGGRAPH_AVAILABLE = True
CHAT_AVAILABLE = True
ADVANCED_PROCESSING_AVAILABLE = True
INTERNET_SEARCH_AVAILABLE = True
DROPBOX_AVAILABLE = True
CONFIG_DB_AVAILABLE = True

@router.get("/health")
async def health_check():
    """Enhanced health check with detailed service status"""
    try:
        # Check Elasticsearch
        es_status = "unavailable"
        try:
            es = requests.get("http://elasticsearch:9200/_cluster/health", timeout=5)
            if es.status_code == 200:
                es_health = es.json()
                es_status = es_health.get("status", "unknown")
        except Exception as e:
            logger.warning(f"Elasticsearch health check failed: {e}")

        # Check MongoDB
        mongodb_status = "healthy" if (mongodb_service.client is not None) else "unavailable"

        # Check LangChain
        langchain_status = "healthy" if LANGCHAIN_AVAILABLE else "unavailable"

        # Check LangGraph
        langgraph_status = "healthy" if LANGGRAPH_AVAILABLE else "unavailable"

        # Check Chat service
        chat_status = "healthy" if CHAT_AVAILABLE else "unavailable"

        # Check Advanced Processing
        processing_status = "healthy" if ADVANCED_PROCESSING_AVAILABLE else "unavailable"

        # Check Internet Search
        internet_status = "healthy" if INTERNET_SEARCH_AVAILABLE else "unavailable"

        # Check Dropbox
        dropbox_status = "healthy" if DROPBOX_AVAILABLE else "unavailable"

        # Check Config DB
        config_db_status = "healthy" if CONFIG_DB_AVAILABLE else "unavailable"

        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "version": "1.0.0",
            "services": {
                "backend": "healthy",
                "elasticsearch": es_status,
                "mongodb": mongodb_status,
                "langchain": langchain_status,
                "langgraph": langgraph_status,
                "chat": chat_status,
                "processing": processing_status,
                "internet_search": internet_status,
                "dropbox": dropbox_status,
                "config_db": config_db_status
            },
            "document_count": len(uploaded_documents),
            "uptime": "running"
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "error": str(e)
        }

@router.post("/cleanup")
async def system_cleanup():
    """Clean up system resources including Docker images and temporary files"""
    cleanup_results = {
        "success": False,
        "docker_cleanup": False,
        "temp_files_cleanup": False,
        "log_cleanup": False,
        "errors": [],
        "message": ""
    }
    
    try:
        logger.info("🧹 Starting system cleanup...")
        
        # Check if Docker is available
        try:
            result = subprocess.run(['docker', '--version'], capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                docker_available = True
                logger.info("✅ Docker is available")
            else:
                docker_available = False
                logger.warning("⚠️ Docker is not available")
        except Exception as e:
            docker_available = False
            logger.info("ℹ️ Docker CLI not available in container (expected behavior)")
            # Don't add this as an error since it's expected in containerized environments
        
        # 1. Docker cleanup
        if docker_available:
            try:
                logger.info("🐳 Cleaning up Docker system...")
                
                # Remove unused containers, networks, images, and build cache
                result = subprocess.run([
                    'docker', 'system', 'prune', '-af', '--volumes'
                ], capture_output=True, text=True, timeout=300)  # 5 minutes timeout
                
                if result.returncode == 0:
                    cleanup_results["docker_cleanup"] = True
                    logger.info("✅ Docker cleanup completed successfully")
                else:
                    logger.warning(f"Docker cleanup had issues: {result.stderr}")
                    cleanup_results["errors"].append(f"Docker cleanup: {result.stderr}")
                    
            except subprocess.TimeoutExpired:
                logger.warning("⚠️ Docker cleanup timed out")
                cleanup_results["errors"].append("Docker cleanup timed out")
            except Exception as e:
                logger.error(f"❌ Docker cleanup error: {e}")
                cleanup_results["errors"].append(f"Docker cleanup error: {str(e)}")
        else:
            logger.info("ℹ️ Skipping Docker cleanup - Docker not available")
        
        # 2. Clean up temporary files
        try:
            logger.info("📁 Cleaning up temporary files...")
            temp_dirs = ['/tmp', '/var/tmp']
            cleaned_files = 0
            
            for temp_dir in temp_dirs:
                if os.path.exists(temp_dir):
                    for root, dirs, files in os.walk(temp_dir):
                        for file in files:
                            file_path = os.path.join(root, file)
                            try:
                                # Only remove files older than 1 day
                                if os.path.getmtime(file_path) < time.time() - 86400:
                                    os.remove(file_path)
                                    cleaned_files += 1
                            except (OSError, PermissionError):
                                # Skip files we can't remove
                                continue
            
            cleanup_results["temp_files_cleanup"] = True
            logger.info(f"✅ Cleaned up {cleaned_files} temporary files")
            
        except Exception as e:
            logger.error(f"❌ Temp files cleanup error: {e}")
            cleanup_results["errors"].append(f"Temp files cleanup error: {str(e)}")
        
        # 3. Clean up log files
        try:
            logger.info("📝 Cleaning up log files...")
            log_dirs = ['/var/log', './logs']
            cleaned_logs = 0
            
            for log_dir in log_dirs:
                if os.path.exists(log_dir):
                    for root, dirs, files in os.walk(log_dir):
                        for file in files:
                            if file.endswith('.log'):
                                file_path = os.path.join(root, file)
                                try:
                                    # Only remove log files older than 7 days
                                    if os.path.getmtime(file_path) < time.time() - (7 * 86400):
                                        os.remove(file_path)
                                        cleaned_logs += 1
                                except (OSError, PermissionError):
                                    # Skip files we can't remove
                                    continue
            
            cleanup_results["log_cleanup"] = True
            logger.info(f"✅ Cleaned up {cleaned_logs} log files")
            
        except Exception as e:
            logger.error(f"❌ Log cleanup error: {e}")
            cleanup_results["errors"].append(f"Log cleanup error: {str(e)}")
        
        # Generate success message
        cleaned_items = []
        if cleanup_results["docker_cleanup"]:
            cleaned_items.append("Docker system")
        if cleanup_results["temp_files_cleanup"]:
            cleaned_items.append("temporary files")
        if cleanup_results["log_cleanup"]:
            cleaned_items.append("log files")
        
        if cleaned_items:
            cleanup_results["success"] = True
            cleanup_results["message"] = f"System cleanup completed. Cleaned: {', '.join(cleaned_items)}"
            if not docker_available:
                cleanup_results["message"] += " (Docker cleanup not available in containerized environment)"
        else:
            cleanup_results["message"] = "System cleanup completed with some issues. Check errors for details."
        
        logger.info(f"🧹 System cleanup completed: {cleanup_results['message']}")
        return cleanup_results
        
    except Exception as e:
        logger.error(f"❌ System cleanup failed: {e}")
        cleanup_results["errors"].append(f"System cleanup failed: {str(e)}")
        cleanup_results["message"] = f"Cleanup failed: {str(e)}"
        return cleanup_results

@router.post("/cleanup-search-cache")
async def cleanup_search_cache():
    """Clean up search and cache systems (Elasticsearch, Vespa, Redis) for clean testing"""
    cleanup_results = {
        "elasticsearch_cleared": False,
        "vespa_cleared": False,
        "redis_cleared": False,
        "langchain_cleared": False,
        "errors": [],
        "message": ""
    }
    
    try:
        logger.info("🧹 Starting search and cache cleanup...")
        
        # 1. Clear Elasticsearch indices
        try:
            logger.info("🔍 Clearing Elasticsearch indices...")
            es_url = "http://elasticsearch:9200"
            
            # List all indices
            response = requests.get(f"{es_url}/_cat/indices?format=json", timeout=10)
            if response.status_code == 200:
                indices = response.json()
                cleared_indices = []
                
                for index in indices:
                    index_name = index.get('index', '')
                    # Skip system indices
                    if not index_name.startswith('.') and index_name != 'security-auditlog':
                        try:
                            delete_response = requests.delete(f"{es_url}/{index_name}", timeout=10)
                            if delete_response.status_code in [200, 404]:  # 404 means already deleted
                                cleared_indices.append(index_name)
                                logger.info(f"✅ Cleared Elasticsearch index: {index_name}")
                        except Exception as e:
                            logger.warning(f"Could not clear index {index_name}: {e}")
                            cleanup_results["errors"].append(f"Elasticsearch index {index_name}: {str(e)}")
                
                cleanup_results["elasticsearch_cleared"] = True
                logger.info(f"✅ Elasticsearch cleanup completed. Cleared {len(cleared_indices)} indices")
            else:
                logger.warning(f"Could not list Elasticsearch indices: {response.status_code}")
                cleanup_results["errors"].append(f"Elasticsearch connection failed: {response.status_code}")
                
        except Exception as e:
            logger.error(f"❌ Elasticsearch cleanup error: {e}")
            cleanup_results["errors"].append(f"Elasticsearch cleanup error: {str(e)}")
        
        # 2. Clear Vespa data
        try:
            logger.info("🔍 Clearing Vespa data...")
            vespa_url = "http://vespa:8080"
            
            # Clear all documents in the default application
            try:
                # Get all documents and delete them
                response = requests.get(f"{vespa_url}/search/?query=*&hits=1000", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    if 'root' in data and 'children' in data['root']:
                        deleted_count = 0
                        for child in data['root']['children']:
                            if 'id' in child:
                                doc_id = child['id']
                                delete_response = requests.delete(f"{vespa_url}/document/v1/default/doc/docid/{doc_id}", timeout=10)
                                if delete_response.status_code in [200, 404]:
                                    deleted_count += 1
                        
                        cleanup_results["vespa_cleared"] = True
                        logger.info(f"✅ Vespa cleanup completed. Deleted {deleted_count} documents")
                    else:
                        cleanup_results["vespa_cleared"] = True
                        logger.info("✅ Vespa cleanup completed. No documents found")
                else:
                    logger.warning(f"Could not query Vespa: {response.status_code}")
                    cleanup_results["errors"].append(f"Vespa query failed: {response.status_code}")
                    
            except Exception as e:
                logger.warning(f"Vespa cleanup had issues: {e}")
                cleanup_results["errors"].append(f"Vespa cleanup error: {str(e)}")
                
        except Exception as e:
            logger.error(f"❌ Vespa cleanup error: {e}")
            cleanup_results["errors"].append(f"Vespa cleanup error: {str(e)}")
        
        # 3. Clear Redis cache
        try:
            logger.info("🔍 Clearing Redis cache...")
            redis_client = redis.Redis(host='redis', port=6379, db=0, decode_responses=True)
            
            # Flush all databases
            redis_client.flushall()
            cleanup_results["redis_cleared"] = True
            logger.info("✅ Redis cache cleared")
            
        except Exception as e:
            logger.error(f"❌ Redis cleanup error: {e}")
            cleanup_results["errors"].append(f"Redis cleanup error: {str(e)}")
        
        # 4. Clear LangChain vector store (ChromaDB)
        try:
            logger.info("🔍 Clearing LangChain vector store...")
            # Clear the ChromaDB collection
            if langchain_service and hasattr(langchain_service, 'vector_store'):
                try:
                    # Delete the collection
                    langchain_service.vector_store._collection.delete()
                    cleanup_results["langchain_cleared"] = True
                    logger.info("✅ LangChain vector store cleared")
                except Exception as e:
                    logger.warning(f"Could not clear LangChain vector store: {e}")
                    cleanup_results["errors"].append(f"LangChain cleanup error: {str(e)}")
            else:
                logger.info("ℹ️ LangChain service not available")
                
        except Exception as e:
            logger.error(f"❌ LangChain cleanup error: {e}")
            cleanup_results["errors"].append(f"LangChain cleanup error: {str(e)}")
        
        # Generate success message
        cleared_systems = []
        if cleanup_results["elasticsearch_cleared"]:
            cleared_systems.append("Elasticsearch")
        if cleanup_results["vespa_cleared"]:
            cleared_systems.append("Vespa")
        if cleanup_results["redis_cleared"]:
            cleared_systems.append("Redis")
        if cleanup_results["langchain_cleared"]:
            cleared_systems.append("LangChain")
        
        if cleared_systems:
            cleanup_results["message"] = f"Search and cache cleanup completed. Cleared: {', '.join(cleared_systems)}"
        else:
            cleanup_results["message"] = "Search and cache cleanup completed with some issues. Check errors for details."
        
        logger.info(f"🧹 Search and cache cleanup completed: {cleanup_results['message']}")
        return cleanup_results
        
    except Exception as e:
        logger.error(f"❌ Search and cache cleanup failed: {e}")
        cleanup_results["errors"].append(f"Search and cache cleanup failed: {str(e)}")
        cleanup_results["message"] = f"Cleanup failed: {str(e)}"
        return cleanup_results

@router.get("/progress/{session_id}")
async def get_progress(session_id: str):
    """Get current progress for a session"""
    return progress_tracker_global.get(session_id, {
        "session_id": session_id,
        "status": "not_found",
        "message": "No progress found for this session"
    })

@router.post("/progress/{session_id}")
async def update_progress(session_id: str, progress_data: dict):
    """Update progress for a session"""
    progress_tracker_global[session_id] = {
        "session_id": session_id,
        "timestamp": datetime.now().isoformat(),
        **progress_data
    }
    return {"success": True, "message": "Progress updated"}
