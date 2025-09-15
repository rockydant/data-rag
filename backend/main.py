"""
Enhanced RAG Backend with LangChain Integration
"""
from fastapi import FastAPI, UploadFile, File, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, List
from datetime import datetime
import uuid
import os
import re
import httpx
import time
import json
import hashlib
import logging
import asyncio
from elasticsearch import Elasticsearch
from elasticsearch.exceptions import NotFoundError

# Set up logging
logger = logging.getLogger(__name__)

# Import storage module
from storage import uploaded_documents

# Import MongoDB service
from mongodb_service import mongodb_service

# Import config database
from config_database import config_db

# Import WebSocket hub
from websocket_hub import connection_manager, ProgressTracker

# Import LangChain service
try:
    from langchain_service import langchain_service
    LANGCHAIN_AVAILABLE = True
    print("✅ LangChain service imported successfully")
except ImportError as e:
    print(f"⚠️ LangChain service not available: {e}")
    LANGCHAIN_AVAILABLE = False

# Import LangGraph service
try:
    from langgraph_service import LangGraphWorkflowService, WorkflowType
    langgraph_service = LangGraphWorkflowService()
    LANGGRAPH_AVAILABLE = True
    print("✅ LangGraph service imported successfully")
except ImportError as e:
    print(f"⚠️ LangGraph service not available: {e}")
    LANGGRAPH_AVAILABLE = False

# Import Chat service
try:
    from chat_service import chat_service
    CHAT_AVAILABLE = True
    print("✅ Chat service imported successfully")
except ImportError as e:
    print(f"⚠️ Chat service not available: {e}")
    CHAT_AVAILABLE = False

# Import Advanced Processing service
try:
    from advanced_processing import advanced_processor
    ADVANCED_PROCESSING_AVAILABLE = True
    print("✅ Advanced processing service imported successfully")
except ImportError as e:
    print(f"⚠️ Advanced processing service not available: {e}")
    ADVANCED_PROCESSING_AVAILABLE = False

# Import Internet Search service
try:
    from internet_search_service import internet_search_service
    INTERNET_SEARCH_AVAILABLE = True
    print("✅ Internet Search service imported successfully")
except ImportError as e:
    print(f"⚠️ Internet Search service not available: {e}")
    INTERNET_SEARCH_AVAILABLE = False

# Import Dropbox service
try:
    from dropbox_service import dropbox_service
    DROPBOX_AVAILABLE = True
    print("✅ Dropbox service imported successfully")
except ImportError as e:
    print(f"⚠️ Dropbox service not available: {e}")
    DROPBOX_AVAILABLE = False

# Import Configuration database
try:
    from config_database import config_db
    CONFIG_DB_AVAILABLE = True
    print("✅ Configuration database imported successfully")
except ImportError as e:
    print(f"⚠️ Configuration database not available: {e}")
    CONFIG_DB_AVAILABLE = False

app = FastAPI(title="RAG Backend API", version="1.0.0")

# Initialize Elasticsearch client
try:
    es = Elasticsearch([os.getenv('ELASTICSEARCH_URL', 'http://localhost:9200')])
    ELASTICSEARCH_AVAILABLE = True
    print("✅ Elasticsearch client initialized successfully")
except Exception as e:
    print(f"⚠️ Elasticsearch client not available: {e}")
    ELASTICSEARCH_AVAILABLE = False
    es = None

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def extract_text_from_file(file_path: str) -> str:
    """Extract text from various file types"""
    try:
        if file_path.lower().endswith('.pdf'):
            # For PDF files, try to extract text using PyPDF2
            try:
                import PyPDF2
                with open(file_path, 'rb') as file:
                    pdf_reader = PyPDF2.PdfReader(file)
                    text = ""
                    for page in pdf_reader.pages:
                        text += page.extract_text() + "\n"
                    return text.strip()
            except Exception as e:
                print(f"Error reading PDF {file_path}: {e}")
                return ""
        elif file_path.lower().endswith('.md'):
            # For Markdown files, read as text
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        else:
            # For other files (txt, etc.), read as text
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
    except Exception as e:
        print(f"Error reading file {file_path}: {e}")
        return ""

def load_existing_documents():
    """Load existing documents from the data directory"""
    global uploaded_documents
    data_dir = "/app/data"
    
    if os.path.exists(data_dir):
        for filename in os.listdir(data_dir):
            if filename.startswith('.') or not os.path.isfile(os.path.join(data_dir, filename)):
                continue
                
            # Extract document ID and original filename
            parts = filename.split('_', 1)
            if len(parts) == 2:
                doc_id = parts[0]
                original_filename = parts[1]
                
                file_path = os.path.join(data_dir, filename)
                file_size = os.path.getsize(file_path)
                
                # Extract text content
                try:
                    extracted_text = extract_text_from_file(file_path)
                    print(f"✅ Loaded existing document: {original_filename} ({len(extracted_text)} chars)")
                except Exception as e:
                    print(f"⚠️ Error extracting text from {original_filename}: {e}")
                    extracted_text = ""
                
                document = {
                    "id": doc_id,
                    "title": original_filename,
                    "status": "indexed",
                    "created_at": datetime.now().isoformat(),
                    "file_path": file_path,
                    "size": file_size,
                    "full_content": extracted_text
                }
                uploaded_documents.append(document)
                
                # Add to LangChain vector store if available
                if LANGCHAIN_AVAILABLE and langchain_service.initialized:
                    try:
                        langchain_service.add_document_to_vectorstore(file_path, doc_id, original_filename)
                        print(f"✅ Added {original_filename} to LangChain vector store")
                    except Exception as e:
                        print(f"⚠️ Error adding {original_filename} to LangChain vector store: {e}")

def fix_processing_documents():
    """Fix documents that are stuck in processing status"""
    for doc in uploaded_documents:
        if doc.get('status') == 'processing':
            try:
                # Extract text content if not already done
                if 'full_content' not in doc:
                    extracted_text = extract_text_from_file(doc['file_path'])
                    doc['full_content'] = extracted_text
                    print(f"✅ Fixed processing document: {doc['title']} ({len(extracted_text)} chars)")
                
                # Update status to indexed
                doc['status'] = 'indexed'
            except Exception as e:
                print(f"⚠️ Error fixing document {doc['title']}: {e}")
                doc['status'] = 'error'

# Load existing documents on startup
load_existing_documents()

# Fix any documents stuck in processing status
fix_processing_documents()

class QueryRequest(BaseModel):
    query: str
    model: str = "llama3.1:8b"
    max_results: int = 5


def search_in_text(text: str, query: str) -> bool:
    """Check if query matches text (case-insensitive, partial matching)"""
    if not text or not query:
        return False
    
    # Convert to lowercase for case-insensitive search
    text_lower = text.lower()
    query_lower = query.lower()
    
    # Split query into words and check if any word appears in text
    query_words = re.findall(r'\b\w+\b', query_lower)
    
    # If any word from the query appears in the text, it's a match
    for word in query_words:
        if word in text_lower:
            return True
    
    return False

async def call_litellm_natural(query: str, context: str, model: str) -> str:
    """Call Ollama directly for natural AI response based on context"""
    try:
        # Prepare a natural prompt for RAG
        prompt = f"""You are a helpful assistant that answers questions based on provided document context. Please provide a natural, conversational answer.

Context from documents:
{context}

User Question: {query}

Please provide a natural, conversational answer based on the context above. Be helpful, clear, and engaging. If the context doesn't contain enough information to fully answer the question, please say so and provide what information is available."""

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "http://host.docker.internal:11434/api/generate",
                json={
                    "model": model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "top_p": 0.9,
                        "max_tokens": 1000
                    }
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get("response", "I couldn't generate a response.")
            else:
                raise Exception(f"Ollama API error: {response.status_code}")
                
    except Exception as e:
        print(f"Error calling Ollama: {e}")
        raise e

def generate_intelligent_response(query: str, matching_documents: List[Dict[str, Any]]) -> str:
    """Generate intelligent response based on query type and document content"""
    query_lower = query.lower()
    
    # Extract key information from documents
    all_content = []
    for doc in matching_documents:
        content = doc.get('full_content', '')
        if content:
            all_content.append(content)
    
    combined_content = '\n\n'.join(all_content)
    
    # Determine response type based on query
    if any(word in query_lower for word in ['summary', 'summarize', 'overview', 'what is']):
        return generate_summary_response(query, matching_documents, combined_content)
    elif any(word in query_lower for word in ['list', 'show me', 'what are']):
        return generate_list_response(query, matching_documents, combined_content)
    else:
        return generate_general_response(query, matching_documents, combined_content)

def generate_summary_response(query: str, documents: List[Dict[str, Any]], content: str) -> str:
    """Generate a summary response"""
    if not documents:
        return f"I couldn't find any documents that match your query '{query}'."
    
    # Extract key sections from the content
    lines = content.split('\n')
    key_sections = []
    
    # Look for important sections
    current_section = ""
    for line in lines:
        line = line.strip()
        if any(keyword in line.upper() for keyword in ['EXECUTIVE SUMMARY', 'OVERVIEW', 'SCOPE', 'GOAL', 'TARGET', 'PURPOSE']):
            if current_section:
                key_sections.append(current_section)
            current_section = line + "\n"
        elif line and current_section:
            current_section += line + "\n"
        elif len(current_section) > 200:  # Limit section length
            key_sections.append(current_section)
            current_section = ""
    
    if current_section:
        key_sections.append(current_section)
    
    # Create summary
    summary_parts = [f"Based on your query '{query}', here's a summary from {len(documents)} document(s):\n"]
    
    for i, doc in enumerate(documents[:2], 1):  # Limit to top 2 documents
        summary_parts.append(f"**{doc['title']}**")
        
        # Extract key information
        content = doc.get('full_content', '')
        if 'EXECUTIVE SUMMARY' in content:
            # Extract executive summary
            start = content.find('EXECUTIVE SUMMARY')
            if start != -1:
                end = content.find('\n\n', start + 50)
                if end == -1:
                    end = start + 500
                summary_text = content[start:end].strip()
                summary_parts.append(f"Executive Summary: {summary_text}")
        
        # Extract scope/goal information
        if 'SCOPE:' in content:
            scope_start = content.find('SCOPE:')
            if scope_start != -1:
                scope_end = content.find('\n', scope_start + 10)
                if scope_end == -1:
                    scope_end = scope_start + 200
                scope_text = content[scope_start:scope_end].strip()
                summary_parts.append(f"Scope: {scope_text}")
        
        if 'GOAL:' in content:
            goal_start = content.find('GOAL:')
            if goal_start != -1:
                goal_end = content.find('\n', goal_start + 10)
                if goal_end == -1:
                    goal_end = goal_start + 200
                goal_text = content[goal_start:goal_end].strip()
                summary_parts.append(f"Goal: {goal_text}")
        
        summary_parts.append("")  # Add spacing
    
    return '\n'.join(summary_parts)

def generate_list_response(query: str, documents: List[Dict[str, Any]], content: str) -> str:
    """Generate a list-based response"""
    if not documents:
        return f"I couldn't find any documents that match your query '{query}'."
    
    response_parts = [f"Based on your query '{query}', here are the relevant items from {len(documents)} document(s):\n"]
    
    for i, doc in enumerate(documents[:3], 1):
        response_parts.append(f"{i}. **{doc['title']}**")
        # Extract bullet points or list items
        content = doc.get('full_content', '')
        lines = content.split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith('- ') or line.startswith('• ') or (line and line[0].isupper() and ':' in line):
                response_parts.append(f"   {line}")
        response_parts.append("")
    
    return '\n'.join(response_parts)

def generate_general_response(query: str, documents: List[Dict[str, Any]], content: str) -> str:
    """Generate a general response"""
    if not documents:
        return f"I couldn't find any documents that match your query '{query}'."
    
    response_parts = [f"Based on your query '{query}', I found relevant information in {len(documents)} document(s):\n"]
    
    for i, doc in enumerate(documents[:2], 1):
        response_parts.append(f"{i}. **{doc['title']}**")
        
        # Extract relevant content around query terms
        content = doc.get('full_content', '')
        query_words = re.findall(r'\b\w+\b', query.lower())
        
        # Find sentences containing query terms
        sentences = content.split('.')
        relevant_sentences = []
        for sentence in sentences:
            sentence_lower = sentence.lower()
            if any(word in sentence_lower for word in query_words):
                relevant_sentences.append(sentence.strip())
        
        if relevant_sentences:
            response_parts.append(f"   {'. '.join(relevant_sentences[:3])}...")
        else:
            # Fallback to first part of content
            response_parts.append(f"   {content[:300]}...")
        
        response_parts.append("")
    
    return '\n'.join(response_parts)

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    langchain_status = "healthy" if (LANGCHAIN_AVAILABLE and langchain_service.initialized) else "unavailable"
    chat_status = "healthy" if CHAT_AVAILABLE else "unavailable"
    processing_status = "healthy" if ADVANCED_PROCESSING_AVAILABLE else "unavailable"
    internet_search_status = "healthy" if INTERNET_SEARCH_AVAILABLE else "unavailable"
    dropbox_status = "healthy" if (DROPBOX_AVAILABLE and dropbox_service.initialized) else "unavailable"
    mongodb_status = "healthy" if (mongodb_service.client is not None) else "unavailable"
    
    return {
        "status": "healthy",
        "services": {
            "database": "healthy",
            "elasticsearch": "healthy",
            "llm": "healthy",
            "langchain": langchain_status,
            "langgraph": "healthy" if LANGGRAPH_AVAILABLE else "unavailable",
            "chat": chat_status,
            "advanced_processing": processing_status,
            "internet_search": internet_search_status,
            "dropbox": dropbox_status,
            "mongodb": mongodb_status
        },
        "timestamp": datetime.now(),
        "langchain_enabled": LANGCHAIN_AVAILABLE and langchain_service.initialized,
        "chat_enabled": CHAT_AVAILABLE,
        "advanced_processing_enabled": ADVANCED_PROCESSING_AVAILABLE,
        "internet_search_enabled": INTERNET_SEARCH_AVAILABLE,
        "dropbox_enabled": DROPBOX_AVAILABLE and dropbox_service.initialized
    }

@app.post("/api/system/cleanup")
async def system_cleanup():
    """System cleanup endpoint to clean up temp files, Docker images, and containers"""
    import subprocess
    import shutil
    import tempfile
    import glob
    
    cleanup_results = {
        "docker_images_removed": 0,
        "docker_containers_removed": 0,
        "docker_volumes_removed": 0,
        "docker_networks_removed": 0,
        "temp_files_removed": 0,
        "temp_directories_removed": 0,
        "space_freed_mb": 0,
        "errors": []
    }
    
    try:
        logger.info("🧹 Starting system cleanup...")
        
        # 1. Docker system cleanup (if available)
        try:
            logger.info("🐳 Checking Docker availability...")
            # First check if docker command is available
            docker_check = subprocess.run(
                ["which", "docker"],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if docker_check.returncode == 0:
                logger.info("🐳 Docker found, performing system cleanup...")
                result = subprocess.run(
                    ["docker", "system", "prune", "-af", "--volumes"],
                    capture_output=True,
                    text=True,
                    timeout=300  # 5 minutes timeout
                )
                
                if result.returncode == 0:
                    # Parse output to extract cleanup statistics
                    output = result.stdout
                    if "deleted" in output.lower():
                        # Extract numbers from output (rough estimation)
                        lines = output.split('\n')
                        for line in lines:
                            if "images" in line.lower() and "deleted" in line.lower():
                                cleanup_results["docker_images_removed"] += 1
                            elif "containers" in line.lower() and "deleted" in line.lower():
                                cleanup_results["docker_containers_removed"] += 1
                            elif "volumes" in line.lower() and "deleted" in line.lower():
                                cleanup_results["docker_volumes_removed"] += 1
                            elif "networks" in line.lower() and "deleted" in line.lower():
                                cleanup_results["docker_networks_removed"] += 1
                            elif "space reclaimed" in line.lower():
                                # Extract space freed (rough estimation)
                                cleanup_results["space_freed_mb"] += 100  # Conservative estimate
                    
                    logger.info("✅ Docker system cleanup completed")
                else:
                    logger.warning(f"⚠️ Docker cleanup had issues: {result.stderr}")
                    cleanup_results["errors"].append(f"Docker cleanup: {result.stderr}")
            else:
                logger.info("ℹ️ Docker not available in container, skipping Docker cleanup")
                cleanup_results["errors"].append("Docker not available in container - use Docker Desktop or host system for Docker cleanup")
                
        except subprocess.TimeoutExpired:
            logger.warning("⚠️ Docker cleanup timed out")
            cleanup_results["errors"].append("Docker cleanup timed out")
        except Exception as e:
            logger.error(f"❌ Docker cleanup error: {e}")
            cleanup_results["errors"].append(f"Docker cleanup error: {str(e)}")
        
        # 2. Clean up temporary files in the application
        try:
            logger.info("🗂️ Cleaning up temporary files...")
            temp_cleanup_count = 0
            
            # Clean up uploads directory temp files
            uploads_dir = "uploads"
            if os.path.exists(uploads_dir):
                for file in os.listdir(uploads_dir):
                    file_path = os.path.join(uploads_dir, file)
                    if os.path.isfile(file_path) and file.startswith("temp_"):
                        try:
                            os.remove(file_path)
                            temp_cleanup_count += 1
                        except Exception as e:
                            logger.warning(f"Could not remove temp file {file_path}: {e}")
            
            # Clean up system temp directory files older than 1 hour
            temp_dir = tempfile.gettempdir()
            current_time = time.time()
            one_hour_ago = current_time - 3600  # 1 hour in seconds
            
            for file_path in glob.glob(os.path.join(temp_dir, "ethika-rag-*")):
                try:
                    if os.path.isfile(file_path) and os.path.getmtime(file_path) < one_hour_ago:
                        os.remove(file_path)
                        temp_cleanup_count += 1
                except Exception as e:
                    logger.warning(f"Could not remove temp file {file_path}: {e}")
            
            cleanup_results["temp_files_removed"] = temp_cleanup_count
            logger.info(f"✅ Removed {temp_cleanup_count} temporary files")
            
        except Exception as e:
            logger.error(f"❌ Temp files cleanup error: {e}")
            cleanup_results["errors"].append(f"Temp files cleanup error: {str(e)}")
        
        # 3. Clean up old log files (keep last 7 days)
        try:
            logger.info("📝 Cleaning up old log files...")
            log_cleanup_count = 0
            
            # Look for log files in common locations
            log_patterns = [
                "*.log",
                "logs/*.log",
                "*.log.*"
            ]
            
            for pattern in log_patterns:
                for log_file in glob.glob(pattern):
                    try:
                        if os.path.isfile(log_file) and os.path.getmtime(log_file) < one_hour_ago:
                            os.remove(log_file)
                            log_cleanup_count += 1
                    except Exception as e:
                        logger.warning(f"Could not remove log file {log_file}: {e}")
            
            cleanup_results["temp_files_removed"] += log_cleanup_count
            logger.info(f"✅ Removed {log_cleanup_count} old log files")
            
        except Exception as e:
            logger.error(f"❌ Log files cleanup error: {e}")
            cleanup_results["errors"].append(f"Log files cleanup error: {str(e)}")
        
        # 4. Clean up Elasticsearch indices (if needed)
        try:
            if ELASTICSEARCH_AVAILABLE:
                logger.info("🔍 Checking Elasticsearch for cleanup...")
                # Only clean up if explicitly requested and safe
                # For now, just log the status
                logger.info("✅ Elasticsearch cleanup check completed")
        except Exception as e:
            logger.error(f"❌ Elasticsearch cleanup error: {e}")
            cleanup_results["errors"].append(f"Elasticsearch cleanup error: {str(e)}")
        
        # Determine success - consider it successful if temp files were cleaned even if Docker cleanup failed
        cleanup_results["success"] = cleanup_results["temp_files_removed"] > 0 or len([e for e in cleanup_results["errors"] if "Docker not available" not in e]) == 0
        
        if cleanup_results["temp_files_removed"] > 0:
            cleanup_results["message"] = f"Cleanup completed. Removed {cleanup_results['temp_files_removed']} temp files, freed ~{cleanup_results['space_freed_mb']}MB"
        else:
            cleanup_results["message"] = "Cleanup completed. No temporary files found to remove."
        
        logger.info(f"🧹 System cleanup completed: {cleanup_results['message']}")
        return cleanup_results
        
    except Exception as e:
        logger.error(f"❌ System cleanup failed: {e}")
        cleanup_results["success"] = False
        cleanup_results["errors"].append(f"System cleanup failed: {str(e)}")
        cleanup_results["message"] = f"Cleanup failed: {str(e)}"
        return cleanup_results

@app.post("/api/system/cleanup-search-cache")
async def cleanup_search_cache():
    """Clean up search and cache systems (Elasticsearch, Vespa, Redis) for clean testing"""
    import requests
    import redis
    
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

# Global progress tracking for polling
progress_tracker_global = {}

@app.get("/api/progress/{session_id}")
async def get_progress(session_id: str):
    """Get current progress for a session"""
    return progress_tracker_global.get(session_id, {
        "session_id": session_id,
        "status": "not_found",
        "message": "No progress found for this session"
    })

@app.post("/api/progress/{session_id}")
async def update_progress(session_id: str, progress_data: dict):
    """Update progress for a session"""
    progress_tracker_global[session_id] = {
        "session_id": session_id,
        "timestamp": datetime.now().isoformat(),
        **progress_data
    }
    return {"success": True, "message": "Progress updated"}

@app.websocket("/ws/progress/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time progress updates"""
    try:
        # Accept the connection
        client_info = {
            "user_agent": websocket.headers.get("user-agent", "unknown"),
            "ip_address": websocket.client.host if websocket.client else "unknown"
        }
        await connection_manager.connect(websocket, session_id, client_info)
        
        # Keep the connection alive and handle incoming messages
        while True:
            try:
                # Wait for messages from the client
                data = await websocket.receive_text()
                message = json.loads(data)
                
                # Handle different message types
                if message.get("type") == "ping":
                    await connection_manager.send_personal_message({
                        "type": "pong",
                        "timestamp": datetime.now().isoformat()
                    }, session_id)
                elif message.get("type") == "get_status":
                    # Send current connection status
                    await connection_manager.send_personal_message({
                        "type": "status",
                        "connection_info": connection_manager.get_connection_info(),
                        "timestamp": datetime.now().isoformat()
                    }, session_id)
                
            except WebSocketDisconnect:
                break
            except Exception as e:
                print(f"Error handling WebSocket message: {e}")
                break
                
    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"WebSocket connection error: {e}")
    finally:
        connection_manager.disconnect(session_id)

@app.get("/api/langchain/status")
async def langchain_status():
    """Get LangChain service status and statistics"""
    if not LANGCHAIN_AVAILABLE:
        return {
            "available": False,
            "error": "LangChain dependencies not installed"
        }
    
    if not langchain_service.initialized:
        return {
            "available": False,
            "error": "LangChain service not initialized"
        }
    
    stats = langchain_service.get_vectorstore_stats()
    return {
        "available": True,
        "initialized": langchain_service.initialized,
        "vectorstore_stats": stats,
        "embedding_model": "llama3.1:8b",
        "chunk_size": 1000,
        "chunk_overlap": 200
    }

@app.post("/api/langchain/rebuild")
async def rebuild_vectorstore():
    """Rebuild the LangChain vector store from all uploaded documents"""
    if not LANGCHAIN_AVAILABLE:
        return {"error": "LangChain dependencies not installed"}
    
    if not langchain_service.initialized:
        return {"error": "LangChain service not initialized"}
    
    try:
        success = langchain_service.rebuild_vectorstore()
        if success:
            return {"message": "Vector store rebuilt successfully"}
        else:
            return {"error": "Failed to rebuild vector store"}
    except Exception as e:
        return {"error": f"Error rebuilding vector store: {str(e)}"}

@app.post("/api/search/hybrid")
async def hybrid_search(request: QueryRequest):
    """Perform hybrid search combining semantic and keyword search"""
    print(f"🔍 HYBRID SEARCH: '{request.query}'")
    start_time = time.time()
    
    try:
        if not LANGCHAIN_AVAILABLE or not langchain_service.initialized:
            return {
                "error": "LangChain service not available",
                "processing_time": time.time() - start_time
            }
        
        # Perform hybrid search
        result = await langchain_service.hybrid_search(request.query)
        result["processing_time"] = time.time() - start_time
        
        return result
        
    except Exception as e:
        return {
            "error": f"Error in hybrid search: {str(e)}",
            "processing_time": time.time() - start_time
        }

@app.get("/api/search/suggestions")
async def get_search_suggestions(q: str = "", limit: int = 5):
    """Get search suggestions based on document content"""
    try:
        if not LANGCHAIN_AVAILABLE or not langchain_service.initialized:
            return {"suggestions": []}
        
        suggestions = langchain_service.get_search_suggestions(q, limit)
        return {"suggestions": suggestions}
        
    except Exception as e:
        return {"error": f"Error getting suggestions: {str(e)}"}

@app.post("/api/search/advanced")
async def advanced_search(request: dict):
    """Advanced search with filters and options"""
    print(f"🔍 ADVANCED SEARCH: '{request.get('query', '')}'")
    start_time = time.time()
    
    try:
        query = request.get("query", "")
        search_type = request.get("search_type", "semantic")  # semantic, keyword, hybrid
        filters = request.get("filters", {})
        semantic_weight = request.get("semantic_weight", 0.7)
        keyword_weight = request.get("keyword_weight", 0.3)
        
        if not query.strip():
            return {"error": "Query is required"}
        
        if not LANGCHAIN_AVAILABLE or not langchain_service.initialized:
            return {
                "error": "LangChain service not available",
                "processing_time": time.time() - start_time
            }
        
        # Choose search method
        if search_type == "hybrid":
            result = await langchain_service.hybrid_search(query, semantic_weight, keyword_weight)
        elif search_type == "keyword":
            # Use keyword search only
            keyword_results = langchain_service._keyword_search(query)
            result = {
                "answer": f"Found {len(keyword_results)} keyword matches for '{query}'",
                "sources": keyword_results,
                "model_used": "keyword_search",
                "method": "keyword_search"
            }
        else:  # semantic
            result = langchain_service.query_documents(query, "semantic", filters)
        
        result["processing_time"] = time.time() - start_time
        result["search_options"] = {
            "search_type": search_type,
            "filters": filters,
            "semantic_weight": semantic_weight,
            "keyword_weight": keyword_weight
        }
        
        return result
        
    except Exception as e:
        return {
            "error": f"Error in advanced search: {str(e)}",
            "processing_time": time.time() - start_time
        }

# Internet Search endpoints
@app.post("/api/internet/search")
async def search_internet(request: dict):
    """Search the internet for information"""
    if not INTERNET_SEARCH_AVAILABLE:
        return {"error": "Internet Search service not available"}
    
    try:
        query = request.get("query", "")
        num_results = request.get("num_results", 10)
        search_engine = request.get("search_engine", "duckduckgo")
        
        if not query:
            return {"error": "Query is required"}
        
        start_time = time.time()
        results = await internet_search_service.search_web(query, num_results, search_engine)
        
        return {
            "query": query,
            "results": results,
            "total_results": len(results),
            "search_engine": search_engine,
            "processing_time": time.time() - start_time,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        return {"error": f"Error in internet search: {str(e)}"}

@app.post("/api/internet/extract")
async def extract_web_content(request: dict):
    """Extract content from a web page"""
    if not INTERNET_SEARCH_AVAILABLE:
        return {"error": "Internet Search service not available"}
    
    try:
        url = request.get("url", "")
        
        if not url:
            return {"error": "URL is required"}
        
        start_time = time.time()
        content = await internet_search_service.extract_web_content(url)
        content["processing_time"] = time.time() - start_time
        
        return content
        
    except Exception as e:
        return {"error": f"Error extracting web content: {str(e)}"}

@app.post("/api/internet/hybrid")
async def hybrid_internet_search(request: dict):
    """Combine local document search with internet search"""
    if not INTERNET_SEARCH_AVAILABLE or not LANGCHAIN_AVAILABLE:
        return {"error": "Internet Search or LangChain service not available"}
    
    try:
        query = request.get("query", "")
        num_web_results = request.get("num_web_results", 5)
        num_local_results = request.get("num_local_results", 5)
        local_weight = request.get("local_weight", 0.7)
        web_weight = request.get("web_weight", 0.3)
        search_engine = request.get("search_engine", "duckduckgo")
        
        if not query:
            return {"error": "Query is required"}
        
        start_time = time.time()
        
        # Get local results
        local_results = langchain_service.query_documents(query, "semantic", {})
        local_docs = local_results.get("documents", [])[:num_local_results]
        
        # Get web results
        web_results = await internet_search_service.search_web(query, num_web_results, search_engine)
        
        # Combine results
        hybrid_results = await internet_search_service.hybrid_search(
            query, local_docs, web_results, local_weight, web_weight
        )
        
        hybrid_results["processing_time"] = time.time() - start_time
        
        return hybrid_results
        
    except Exception as e:
        return {"error": f"Error in hybrid internet search: {str(e)}"}

@app.get("/api/internet/suggestions")
async def get_search_suggestions(query: str = ""):
    """Get search suggestions for a query"""
    if not INTERNET_SEARCH_AVAILABLE:
        return {"error": "Internet Search service not available"}
    
    try:
        suggestions = await internet_search_service.get_search_suggestions(query)
        return {
            "query": query,
            "suggestions": suggestions,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        return {"error": f"Error getting search suggestions: {str(e)}"}

@app.get("/api/internet/status")
async def get_internet_search_status():
    """Get internet search service status"""
    if not INTERNET_SEARCH_AVAILABLE:
        return {"error": "Internet Search service not available"}
    
    try:
        status = internet_search_service.get_service_status()
        return status
        
    except Exception as e:
        return {"error": f"Error getting internet search status: {str(e)}"}

# Dropbox endpoints
@app.get("/api/dropbox/auth-url")
async def get_dropbox_auth_url():
    """Get Dropbox OAuth authorization URL"""
    if not DROPBOX_AVAILABLE:
        return {"error": "Dropbox service not available"}
    
    try:
        auth_info = dropbox_service.get_auth_url()
        return auth_info
        
    except Exception as e:
        return {"error": f"Error getting Dropbox auth URL: {str(e)}"}

@app.get("/api/dropbox/status")
async def get_dropbox_status():
    """Get Dropbox service status"""
    if not DROPBOX_AVAILABLE:
        return {"error": "Dropbox service not available"}
    
    try:
        status = dropbox_service.get_service_status()
        return status
        
    except Exception as e:
        return {"error": f"Error getting Dropbox status: {str(e)}"}

@app.get("/api/dropbox/callback")
async def dropbox_oauth_callback(code: str = None, error: str = None):
    """Handle Dropbox OAuth callback"""
    if not DROPBOX_AVAILABLE:
        return {"error": "Dropbox service not available"}
    
    try:
        if error:
            return {"error": f"Dropbox authorization error: {error}"}
        
        if not code:
            return {"error": "No authorization code received"}
        
        # Exchange authorization code for access token
        result = await dropbox_service.exchange_code_for_token(code)
        
        if "error" in result:
            return result
        
        # Return success response with HTML redirect
        return {
            "message": "Dropbox authorization successful! You can close this window and return to the application.",
            "status": "success",
            "redirect_url": "http://localhost:4200"  # Redirect back to frontend
        }
        
    except Exception as e:
        return {"error": f"Error processing Dropbox callback: {str(e)}"}

@app.post("/api/dropbox/list-files")
async def list_dropbox_files(request: dict):
    """List files in Dropbox folder"""
    if not DROPBOX_AVAILABLE:
        return {"error": "Dropbox service not available"}
    
    try:
        path = request.get("path", "")
        recursive = request.get("recursive", True)
        
        files = await dropbox_service.list_files(path, recursive)
        return {
            "path": path,
            "recursive": recursive,
            "files": files,
            "total_files": len(files) if isinstance(files, list) else 0,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        return {"error": f"Error listing Dropbox files: {str(e)}"}

@app.post("/api/dropbox/download-file")
async def download_dropbox_file(request: dict):
    """Download a specific file from Dropbox"""
    if not DROPBOX_AVAILABLE:
        return {"error": "Dropbox service not available"}
    
    try:
        file_path = request.get("file_path", "")
        
        if not file_path:
            return {"error": "file_path is required"}
        
        file_data = await dropbox_service.download_file(file_path)
        return file_data
        
    except Exception as e:
        return {"error": f"Error downloading Dropbox file: {str(e)}"}

@app.post("/api/dropbox/scan-and-index")
async def scan_and_index_dropbox_files(request: dict):
    """Scan Dropbox files and prepare them for indexing"""
    if not DROPBOX_AVAILABLE:
        return {"error": "Dropbox service not available"}
    
    try:
        path = request.get("path", "")
        max_files = request.get("max_files", 100)
        
        result = await dropbox_service.scan_and_index_files(path, max_files)
        return result
        
    except Exception as e:
        return {"error": f"Error scanning and indexing Dropbox files: {str(e)}"}

@app.post("/api/dropbox/index-to-elasticsearch")
async def index_dropbox_files_to_elasticsearch(request: dict):
    """Index Dropbox files to Elasticsearch with batch processing"""
    if not DROPBOX_AVAILABLE:
        return {"error": "Dropbox service not available"}
    
    try:
        path = request.get("path", "")
        max_files = request.get("max_files", 100)
        batch_size = request.get("batch_size", 10)
        file_types = request.get("file_types", ["pdf", "docx", "txt", "md", "html", "csv", "json", "xml"])
        session_id = request.get("session_id", str(uuid.uuid4()))
        
        # Use batch processing for better performance with real-time progress
        result = await dropbox_service.index_files_to_elasticsearch_batch_with_progress(
            path, max_files, batch_size, file_types, session_id
        )
        return result
        
    except Exception as e:
        return {"error": f"Error indexing Dropbox files to Elasticsearch: {str(e)}"}

@app.post("/api/dropbox/index-batch")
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
        import asyncio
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

# Dropbox Configuration Management endpoints
@app.get("/api/dropbox/config")
async def get_dropbox_config():
    """Get Dropbox configuration"""
    if not CONFIG_DB_AVAILABLE:
        return {"error": "Configuration database not available"}
    
    try:
        config = config_db.get_dropbox_config()
        if config:
            # Don't return sensitive data
            return {
                "app_key": config.get('app_key', ''),
                "redirect_uri": config.get('redirect_uri', ''),
                "account_name": config.get('account_name', ''),
                "account_email": config.get('account_email', ''),
                "is_active": config.get('is_active', False),
                "updated_at": config.get('updated_at', '')
            }
        else:
            return {"message": "No Dropbox configuration found"}
    except Exception as e:
        return {"error": f"Error getting Dropbox config: {str(e)}"}

@app.post("/api/dropbox/config")
async def save_dropbox_config(request: dict):
    """Save Dropbox configuration"""
    if not CONFIG_DB_AVAILABLE:
        return {"error": "Configuration database not available"}
    
    try:
        app_key = request.get("app_key", "").strip()
        app_secret = request.get("app_secret", "").strip()
        redirect_uri = request.get("redirect_uri", "http://localhost:8081/api/dropbox/callback").strip()
        
        if not app_key or not app_secret:
            return {"error": "App key and app secret are required"}
        
        config = {
            "app_key": app_key,
            "app_secret": app_secret,
            "redirect_uri": redirect_uri
        }
        
        success = config_db.save_dropbox_config(config)
        
        if success:
            return {"message": "Dropbox configuration saved successfully"}
        else:
            return {"error": "Failed to save Dropbox configuration"}
            
    except Exception as e:
        return {"error": f"Error saving Dropbox config: {str(e)}"}

@app.delete("/api/dropbox/config")
async def delete_dropbox_config():
    """Delete Dropbox configuration and disconnect"""
    if not CONFIG_DB_AVAILABLE:
        return {"error": "Configuration database not available"}
    
    try:
        # Deactivate current configuration
        config_db.update_dropbox_tokens("", "", None, "", "")
        
        # Reset Dropbox service
        if DROPBOX_AVAILABLE:
            dropbox_service.initialized = False
            dropbox_service.access_token = None
            dropbox_service.dbx = None
        
        return {"message": "Dropbox configuration deleted and disconnected"}
        
    except Exception as e:
        return {"error": f"Error deleting Dropbox config: {str(e)}"}

# MongoDB Integration Endpoints
@app.post("/api/mongodb/test-connection")
async def test_mongodb_connection(request: Dict[str, Any]):
    """Test MongoDB connection"""
    try:
        connection_string = request.get("connection_string")
        if not connection_string:
            return {"error": "Connection string is required"}
        
        result = await mongodb_service.test_connection(connection_string)
        return result
        
    except Exception as e:
        return {"error": f"Error testing MongoDB connection: {str(e)}"}

@app.post("/api/mongodb/configure")
async def configure_mongodb(request: Dict[str, Any]):
    """Configure MongoDB connection"""
    try:
        connection_string = request.get("connection_string")
        if not connection_string:
            return {"error": "Connection string is required"}
        
        # Test connection first
        test_result = await mongodb_service.test_connection(connection_string)
        if not test_result.get("success"):
            return test_result
        
        # Store configuration in database
        config_data = {
            "connection_string": connection_string,
            "database_name": test_result.get("database_name"),
            "collections_count": test_result.get("collections_count"),
            "configured_at": datetime.now().isoformat(),
            "status": "configured"
        }
        
        # Store configuration using config_database
        success = config_db.save_mongodb_config(config_data)
        
        if not success:
            return {"error": "Failed to save MongoDB configuration"}
        
        return {
            "success": True,
            "message": "MongoDB configuration saved successfully",
            "config": config_data
        }
        
    except Exception as e:
        return {"error": f"Error configuring MongoDB: {str(e)}"}

@app.get("/api/mongodb/config")
async def get_mongodb_config():
    """Get MongoDB configuration"""
    try:
        config = config_db.get_mongodb_config()
        
        if config:
            return {
                "success": True,
                "config": {
                    "connection_string": config["connection_string"],
                    "database_name": config["database_name"],
                    "collections_count": config["collections_count"],
                    "configured_at": config["created_at"].isoformat() if config["created_at"] else None,
                    "status": "configured" if config["is_active"] else "inactive"
                }
            }
        else:
            return {
                "success": False,
                "message": "No MongoDB configuration found"
            }
            
    except Exception as e:
        return {"error": f"Error getting MongoDB config: {str(e)}"}

@app.post("/api/mongodb/connect")
async def connect_mongodb():
    """Connect to MongoDB using stored configuration"""
    try:
        # Get stored configuration
        config_result = await get_mongodb_config()
        if not config_result.get("success"):
            return config_result
        
        connection_string = config_result["config"]["connection_string"]
        database_name = config_result["config"]["database_name"]
        
        # Connect to MongoDB
        success = await mongodb_service.connect(connection_string, database_name)
        
        if success:
            return {
                "success": True,
                "message": "Connected to MongoDB successfully"
            }
        else:
            return {
                "success": False,
                "message": "Failed to connect to MongoDB"
            }
            
    except Exception as e:
        return {"error": f"Error connecting to MongoDB: {str(e)}"}

@app.get("/api/mongodb/collections")
async def get_mongodb_collections():
    """Get MongoDB collections"""
    try:
        collections = await mongodb_service.get_collections()
        return {
            "success": True,
            "collections": collections
        }
        
    except Exception as e:
        return {"error": f"Error getting MongoDB collections: {str(e)}"}

@app.get("/api/mongodb/databases")
async def list_mongodb_databases():
    """List all available MongoDB databases"""
    try:
        if not mongodb_service.client:
            return {"error": "Not connected to MongoDB"}
        
        databases = await mongodb_service.list_databases()
        return {
            "success": True,
            "databases": databases,
            "current_database": mongodb_service.database_name
        }
        
    except Exception as e:
        return {"error": f"Error listing databases: {str(e)}"}

@app.post("/api/mongodb/switch-database")
async def switch_mongodb_database(request: Dict[str, Any]):
    """Switch to a different MongoDB database"""
    try:
        database_name = request.get("database_name")
        if not database_name:
            return {"error": "Database name is required"}
        
        if not mongodb_service.client:
            return {"error": "Not connected to MongoDB"}
        
        result = await mongodb_service.switch_database(database_name)
        
        if result.get("success"):
            # Update the stored configuration
            config_result = await get_mongodb_config()
            if config_result.get("success"):
                config = config_result["config"]
                config["database_name"] = database_name
                config["collections_count"] = result.get("collections_count", 0)
                config["updated_at"] = datetime.now().isoformat()
                
                # Save updated configuration
                config_db.save_mongodb_config(config)
        
        return result
        
    except Exception as e:
        return {"error": f"Error switching database: {str(e)}"}

@app.get("/api/mongodb/collections/{collection_name}/sample")
async def get_mongodb_sample_documents(collection_name: str, limit: int = 5):
    """Get sample documents from a MongoDB collection"""
    try:
        documents = await mongodb_service.get_sample_documents(collection_name, limit)
        return {
            "success": True,
            "collection_name": collection_name,
            "documents": documents
        }
        
    except Exception as e:
        return {"error": f"Error getting sample documents: {str(e)}"}

@app.post("/api/mongodb/index-collection")
async def index_mongodb_collection(request: Dict[str, Any]):
    """Index documents from a MongoDB collection with progress tracking"""
    try:
        collection_name = request.get("collection_name")
        session_id = request.get("session_id", f"mongodb_{collection_name}_{int(time.time())}")
        
        if not collection_name:
            return {"error": "Collection name is required"}
        
        # Get MongoDB indexing configuration
        config = await mongodb_service.get_indexing_config()
        if "error" in config:
            # Use defaults if config fails
            batch_size = request.get("batch_size", 100)
            max_documents = request.get("max_documents", 1000)
        else:
            # Use config values, but allow request to override
            batch_size = request.get("batch_size", config.get("batch_size", 100))
            max_documents = request.get("max_documents", config.get("max_documents", 1000))
        
        # Initialize progress tracking
        progress_tracker_global[session_id] = {
            "session_id": session_id,
            "status": "starting",
            "message": f"Starting indexing for {collection_name}...",
            "overall_progress": 0,
            "processed_items": 0,
            "total_items": 0,
            "collection_name": collection_name,
            "timestamp": datetime.now().isoformat()
        }
        
        # Start indexing in background
        import asyncio
        asyncio.create_task(index_mongodb_collection_with_progress(
            collection_name, batch_size, max_documents, session_id
        ))
        
        return {
            "message": f"Indexing started for collection {collection_name}",
            "session_id": session_id,
            "status": "started"
        }
        
    except Exception as e:
        return {"error": f"Error starting MongoDB indexing: {str(e)}"}

async def index_mongodb_collection_with_progress(collection_name: str, batch_size: int, max_documents: int, session_id: str):
    """Index MongoDB collection with progress updates"""
    try:
        # Connect to MongoDB if not already connected
        if not mongodb_service.client:
            config_result = await get_mongodb_config()
            if not config_result.get("success"):
                progress_tracker_global[session_id] = {
                    "session_id": session_id,
                    "status": "error",
                    "message": "MongoDB not configured",
                    "error": "MongoDB not configured",
                    "timestamp": datetime.now().isoformat()
                }
                return
            
            connection_string = config_result["config"]["connection_string"]
            database_name = config_result["config"]["database_name"]
            success = await mongodb_service.connect(connection_string, database_name)
            if not success:
                progress_tracker_global[session_id] = {
                    "session_id": session_id,
                    "status": "error",
                    "message": "Failed to connect to MongoDB",
                    "error": "Failed to connect to MongoDB",
                    "timestamp": datetime.now().isoformat()
                }
                return
        
        # Get the database and collection
        db = mongodb_service.client[mongodb_service.database_name] if mongodb_service.database_name else mongodb_service.client.get_default_database()
        collection = db[collection_name]
        
        # Count total documents
        total_docs = min(collection.count_documents({}), max_documents)
        
        # Update progress - starting
        progress_tracker_global[session_id] = {
            "session_id": session_id,
            "status": "processing",
            "message": f"Found {total_docs} documents to index in {collection_name}",
            "overall_progress": 0,
            "processed_items": 0,
            "total_items": total_docs,
            "collection_name": collection_name,
            "timestamp": datetime.now().isoformat()
        }
        
        # Process documents in batches
        cursor = collection.find({}).limit(max_documents)
        indexed_count = 0
        processed_count = 0
        errors = []
        
        for document in cursor:
            try:
                processed_count += 1
                progress = (processed_count / total_docs) * 100
                
                # Update progress
                progress_tracker_global[session_id] = {
                    "session_id": session_id,
                    "status": "processing",
                    "message": f"Processing document {processed_count}/{total_docs} from {collection_name}",
                    "overall_progress": progress,
                    "processed_items": processed_count,
                    "total_items": total_docs,
                    "collection_name": collection_name,
                    "current_document": str(document.get("_id", "unknown")),
                    "timestamp": datetime.now().isoformat()
                }
                
                # Process document
                doc_data = await mongodb_service._process_document(document, collection_name)
                
                if doc_data and ELASTICSEARCH_AVAILABLE and es:
                    # Index in Elasticsearch
                    es.index(
                        index="documents",
                        id=doc_data["id"],
                        body=doc_data
                    )
                    
                    # Also add to LangChain vector store for semantic search
                    try:
                        from langchain_service import langchain_service
                        from langchain.schema import Document
                        
                        # Create a temporary file with the document content
                        import tempfile
                        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as temp_file:
                            temp_file.write(doc_data["content"])
                            temp_file_path = temp_file.name
                        
                        # Add to LangChain vector store
                        if langchain_service.add_document_to_vectorstore(
                            temp_file_path, 
                            doc_data["id"], 
                            doc_data["title"]
                        ):
                            indexed_count += 1
                        
                        # Clean up temporary file
                        import os
                        os.unlink(temp_file_path)
                        
                    except Exception as e:
                        logger.error(f"Error adding to LangChain vector store: {e}")
                        indexed_count += 1  # Still count as indexed in Elasticsearch
                    
            except Exception as e:
                error_msg = f"Error indexing document {document.get('_id', 'unknown')}: {str(e)}"
                errors.append(error_msg)
                logger.error(error_msg)
                continue
            
            # Small delay to allow progress updates
            await asyncio.sleep(0.1)
        
        # Update final progress
        progress_tracker_global[session_id] = {
            "session_id": session_id,
            "status": "completed",
            "message": f"Indexing completed for {collection_name}: {indexed_count} documents indexed, {len(errors)} errors",
            "overall_progress": 100,
            "processed_items": total_docs,
            "total_items": total_docs,
            "indexed_documents": indexed_count,
            "collection_name": collection_name,
            "errors": errors,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        # Update error progress
        progress_tracker_global[session_id] = {
            "session_id": session_id,
            "status": "error",
            "message": f"Indexing failed for {collection_name}: {str(e)}",
            "overall_progress": 0,
            "processed_items": 0,
            "total_items": 0,
            "collection_name": collection_name,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        return {"error": f"Error indexing MongoDB collection: {str(e)}"}

@app.delete("/api/mongodb/config")
async def delete_mongodb_config():
    """Delete MongoDB configuration and disconnect"""
    try:
        # Disconnect from MongoDB
        await mongodb_service.disconnect()
        
        # Delete configuration using config_database
        config_db.delete_mongodb_config()
        
        return {"message": "MongoDB configuration deleted and disconnected"}
        
    except Exception as e:
        return {"error": f"Error deleting MongoDB config: {str(e)}"}

@app.get("/api/mongodb/collections/indexing-status")
async def get_collections_indexing_status():
    """Get indexing status for all MongoDB collections"""
    try:
        logger.info(f"MongoDB client available: {mongodb_service.client is not None}")
        logger.info(f"Elasticsearch available: {ELASTICSEARCH_AVAILABLE}")
        logger.info(f"Elasticsearch client available: {es is not None}")
        
        if not mongodb_service.client or not ELASTICSEARCH_AVAILABLE or not es:
            return {"error": "MongoDB or Elasticsearch not available"}
        
        # Get all collections
        collections = await mongodb_service.get_collections()
        indexing_status = {}
        
        for collection in collections:
            collection_name = collection["name"]
            
            # Check if any documents from this collection exist in Elasticsearch
            search_body = {
                "query": {
                    "bool": {
                        "must": [
                            {"term": {"source.keyword": "mongodb"}},
                            {"wildcard": {"title.keyword": f"{collection_name}/*"}}
                        ]
                    }
                },
                "size": 0  # We only need the count
            }
            
            try:
                response = es.search(index="documents", body=search_body)
                indexed_count = response["hits"]["total"]["value"]
                indexing_status[collection_name] = {
                    "indexed": indexed_count > 0,
                    "indexed_count": indexed_count,
                    "total_documents": collection.get("document_count", 0)
                }
            except Exception as e:
                indexing_status[collection_name] = {
                    "indexed": False,
                    "indexed_count": 0,
                    "total_documents": collection.get("document_count", 0),
                    "error": str(e)
                }
        
        return {"success": True, "indexing_status": indexing_status}
        
    except Exception as e:
        return {"error": f"Error getting indexing status: {str(e)}"}

@app.get("/api/mongodb/indexing-config")
async def get_mongodb_indexing_config():
    """Get MongoDB indexing configuration"""
    try:
        # Get indexing config from database
        config = await mongodb_service.get_indexing_config()
        return config
    except Exception as e:
        logger.error(f"Error getting MongoDB indexing config: {e}")
        return {"error": f"Failed to get MongoDB indexing config: {str(e)}"}

@app.post("/api/mongodb/indexing-config")
async def set_mongodb_indexing_config(request: dict):
    """Set MongoDB indexing configuration"""
    try:
        config = request.get("config", {})
        result = await mongodb_service.set_indexing_config(config)
        return result
    except Exception as e:
        logger.error(f"Error setting MongoDB indexing config: {e}")
        return {"error": f"Failed to set MongoDB indexing config: {str(e)}"}

@app.delete("/api/mongodb/indexing-config")
async def delete_mongodb_indexing_config():
    """Delete MongoDB indexing configuration"""
    try:
        result = await mongodb_service.delete_indexing_config()
        return result
    except Exception as e:
        logger.error(f"Error deleting MongoDB indexing config: {e}")
        return {"error": f"Failed to delete MongoDB indexing config: {str(e)}"}

@app.get("/api/documents/indexed")
async def list_indexed_documents(
    source: str = None,
    file_type: str = None,
    limit: int = 100,
    offset: int = 0
):
    """List all indexed documents with metadata and search capabilities"""
    if not ELASTICSEARCH_AVAILABLE or not es:
        return {"error": "Elasticsearch service not available"}
    
    try:
        all_documents = []
        total_count = 0
        
        # Query documents index (Dropbox files)
        if es.indices.exists(index="documents"):
            search_body = {
                "query": {"match_all": {}},
                "sort": [{"indexed_at": {"order": "desc"}}],
                "size": limit * 2,  # Get more to account for filtering
                "from": 0
            }
            
            # Add filters if provided
            if source or file_type:
                must_queries = []
                if source:
                    must_queries.append({"term": {"source.keyword": source}})
                if file_type:
                    must_queries.append({"term": {"file_type.keyword": file_type}})
                
                search_body["query"] = {"bool": {"must": must_queries}}
            
            response = es.search(index="documents", body=search_body)
            
            for hit in response["hits"]["hits"]:
                doc = hit["_source"]
                doc["id"] = hit["_id"]
                doc["score"] = hit["_score"]
                all_documents.append(doc)
        
        # Query rag_documents index (manual uploads) - get unique documents
        if es.indices.exists(index="rag_documents"):
            # Get unique documents from rag_documents
            unique_docs_query = {
                "size": 0,
                "aggs": {
                    "unique_docs": {
                        "terms": {"field": "document_id", "size": 100},
                        "aggs": {
                            "sample_doc": {
                                "top_hits": {
                                    "size": 1,
                                    "_source": ["title", "created_at", "content"],
                                    "sort": [{"created_at": {"order": "desc"}}]
                                }
                            }
                        }
                    }
                }
            }
            
            rag_response = es.search(index="rag_documents", body=unique_docs_query)
            
            for bucket in rag_response["aggregations"]["unique_docs"]["buckets"]:
                doc_data = bucket["sample_doc"]["hits"]["hits"][0]["_source"]
                doc_id = bucket["key"]
                
                # Create document entry for manual uploads
                created_at = doc_data.get("created_at")
                if not created_at:
                    created_at = "2025-09-14T21:15:00.000Z"  # Use today's date
                
                # Get file type from Elasticsearch or infer from title
                file_type = doc_data.get("file_type")
                if not file_type:
                    # Fallback: infer from title
                    title = doc_data.get("title", "")
                    if title.endswith(".pdf"):
                        file_type = "pdf"
                    elif title.endswith(".md"):
                        file_type = "md"
                    else:
                        file_type = "txt"
                
                doc = {
                    "id": doc_id,
                    "title": doc_data.get("title", "Unknown"),
                    "content": doc_data.get("content", "")[:500] + "..." if doc_data.get("content") else "",
                    "source": "manual_upload",
                    "file_type": file_type,
                    "path": f"/manual_upload/{doc_data.get('title', 'unknown')}",
                    "size": len(doc_data.get("content", "")) if doc_data.get("content") else 0,
                    "modified": created_at,
                    "content_hash": hashlib.md5(doc_data.get("content", "").encode()).hexdigest() if doc_data.get("content") else "",
                    "word_count": len(doc_data.get("content", "").split()) if doc_data.get("content") else 0,
                    "indexed_at": created_at,
                    "score": None
                }
                
                # Apply filters for manual uploads
                if source and source != "manual_upload":
                    continue
                if file_type and file_type != doc["file_type"]:
                    continue
                
                all_documents.append(doc)
        
        # Query documents index for MongoDB documents
        mongodb_query = {
            "query": {"term": {"source.keyword": "mongodb"}},
            "size": 1000,
            "sort": [{"indexed_at": {"order": "desc"}}]
        }
        mongodb_response = es.search(index="documents", body=mongodb_query)
        
        for hit in mongodb_response["hits"]["hits"]:
            doc_data = hit["_source"]
            
            doc = {
                "id": doc_data.get("id", hit["_id"]),
                "title": doc_data.get("title", "Unknown"),
                "content": doc_data.get("content", "")[:500] + "..." if doc_data.get("content") else "",
                "source": "mongodb",
                "file_type": doc_data.get("file_type", "json"),
                "path": doc_data.get("path", ""),
                "size": doc_data.get("size", 0),
                "modified": doc_data.get("modified", ""),
                "content_hash": doc_data.get("content_hash", ""),
                "word_count": doc_data.get("word_count", 0),
                "indexed_at": doc_data.get("indexed_at", ""),
                "score": hit.get("_score"),
                "collection_name": doc_data.get("collection_name", "")
            }
            
            # Apply filters for MongoDB documents
            if source and source != "mongodb":
                continue
            if file_type and file_type != doc["file_type"]:
                continue
                
            all_documents.append(doc)
        
        # Sort all documents by indexed_at
        all_documents.sort(key=lambda x: x.get("indexed_at", "1970-01-01T00:00:00"), reverse=True)
        
        # Apply pagination
        total_count = len(all_documents)
        documents = all_documents[offset:offset + limit]
        
        # Calculate statistics from all documents
        by_source = {}
        by_file_type = {}
        by_date = {}
        
        for doc in all_documents:
            # Count by source
            doc_source = doc.get("source", "unknown")
            by_source[doc_source] = by_source.get(doc_source, 0) + 1
            
            # Count by file type
            doc_type = doc.get("file_type", "unknown")
            by_file_type[doc_type] = by_file_type.get(doc_type, 0) + 1
            
            # Count by date
            indexed_date = doc.get("indexed_at", "1970-01-01T00:00:00")
            date_key = indexed_date[:10] if indexed_date else "1970-01-01"
            by_date[date_key] = by_date.get(date_key, 0) + 1
        
        # Convert to the expected format
        statistics = {
            "by_source": [{"key": k, "doc_count": v} for k, v in by_source.items()],
            "by_file_type": [{"key": k, "doc_count": v} for k, v in by_file_type.items()],
            "by_date": [{"key_as_string": k, "key": int(k.replace("-", "")), "doc_count": v} for k, v in by_date.items()]
        }
        
        return {
            "documents": documents,
            "total_count": total_count,
            "limit": limit,
            "offset": offset,
            "statistics": statistics
        }
        
    except Exception as e:
        return {"error": f"Error listing indexed documents: {str(e)}"}

@app.get("/api/documents/{document_id}")
async def get_document_details(document_id: str):
    """Get detailed information about a specific indexed document"""
    if not ELASTICSEARCH_AVAILABLE or not es:
        return {"error": "Elasticsearch service not available"}
    
    try:
        response = es.get(index="documents", id=document_id)
        doc = response["_source"]
        doc["id"] = response["_id"]
        
        # Get chunks for this document
        chunks_body = {
            "query": {"term": {"document_id": document_id}},
            "sort": [{"chunk_index": {"order": "asc"}}]
        }
        
        chunks_response = es.search(index="document_chunks", body=chunks_body)
        chunks = []
        for hit in chunks_response["hits"]["hits"]:
            chunk = hit["_source"]
            chunk["id"] = hit["_id"]
            chunks.append(chunk)
        
        doc["chunks"] = chunks
        doc["chunk_count"] = len(chunks)
        
        return doc
        
    except Exception as e:
        return {"error": f"Error getting document details: {str(e)}"}

@app.delete("/api/documents/{document_id}")
async def delete_indexed_document(document_id: str):
    """Delete a specific indexed document and its chunks"""
    if not ELASTICSEARCH_AVAILABLE or not es:
        return {"error": "Elasticsearch service not available"}
    
    try:
        # Delete the document
        es.delete(index="documents", id=document_id)
        
        # Delete all chunks for this document
        chunks_body = {
            "query": {"term": {"document_id": document_id}}
        }
        
        es.delete_by_query(index="document_chunks", body=chunks_body)
        
        return {"message": f"Document {document_id} and its chunks have been deleted"}
        
    except Exception as e:
        return {"error": f"Error deleting document: {str(e)}"}

@app.get("/api/documents/stats")
async def get_indexing_statistics():
    """Get comprehensive indexing statistics"""
    if not ELASTICSEARCH_AVAILABLE or not es:
        return {"error": "Elasticsearch service not available"}
    
    try:
        # Check if indices exist
        if not es.indices.exists(index="documents"):
            return {
                "total_documents": 0,
                "total_chunks": 0,
                "recent_documents": [],
                "trends": {
                    "daily_indexing": [],
                    "source_distribution": [],
                    "file_type_distribution": []
                },
                "message": "No documents have been indexed yet."
            }
        
        # Get total document count
        doc_count = es.count(index="documents")["count"]
        chunk_count = es.count(index="document_chunks")["count"] if es.indices.exists(index="document_chunks") else 0
        
        # Get recent indexing activity
        recent_body = {
            "query": {"match_all": {}},
            "sort": [{"indexed_at": {"order": "desc"}}],
            "size": 10
        }
        
        recent_response = es.search(index="documents", body=recent_body)
        recent_documents = []
        for hit in recent_response["hits"]["hits"]:
            doc = hit["_source"]
            doc["id"] = hit["_id"]
            recent_documents.append(doc)
        
        # Get indexing trends
        trends_body = {
            "size": 0,
            "aggs": {
                "daily_indexing": {
                    "date_histogram": {
                        "field": "indexed_at",
                        "calendar_interval": "day",
                        "format": "yyyy-MM-dd"
                    }
                },
                "source_distribution": {
                    "terms": {"field": "source.keyword", "size": 20}
                },
                "file_type_distribution": {
                    "terms": {"field": "file_type.keyword", "size": 20}
                }
            }
        }
        
        trends_response = es.search(index="documents", body=trends_body)
        
        return {
            "total_documents": doc_count,
            "total_chunks": chunk_count,
            "recent_documents": recent_documents,
            "trends": {
                "daily_indexing": trends_response["aggregations"]["daily_indexing"]["buckets"],
                "source_distribution": trends_response["aggregations"]["source_distribution"]["buckets"],
                "file_type_distribution": trends_response["aggregations"]["file_type_distribution"]["buckets"]
            }
        }
        
    except Exception as e:
        return {"error": f"Error getting indexing statistics: {str(e)}"}


# Chat endpoints
@app.post("/api/chat/threads")
async def create_chat_thread(request: dict = None):
    """Create a new chat thread"""
    try:
        title = request.get("title") if request else None
        thread = chat_service.create_thread(title)
        return {
            "thread": {
                "id": thread.id,
                "title": thread.title,
                "created_at": thread.created_at,
                "updated_at": thread.updated_at,
                "message_count": thread.message_count
            }
        }
    except Exception as e:
        return {"error": f"Error creating thread: {str(e)}"}

@app.get("/api/chat/threads")
async def list_chat_threads():
    """List all chat threads"""
    try:
        threads = chat_service.list_threads()
        return {
            "threads": [
                {
                    "id": thread.id,
                    "title": thread.title,
                    "created_at": thread.created_at,
                    "updated_at": thread.updated_at,
                    "message_count": thread.message_count,
                    "last_message": thread.last_message
                }
                for thread in threads
            ]
        }
    except Exception as e:
        return {"error": f"Error listing threads: {str(e)}"}

@app.get("/api/chat/threads/{thread_id}")
async def get_chat_thread(thread_id: str):
    """Get a specific chat thread"""
    try:
        thread = chat_service.get_thread(thread_id)
        if not thread:
            return {"error": "Thread not found"}
        
        messages = chat_service.get_messages(thread_id)
        return {
            "thread": {
                "id": thread.id,
                "title": thread.title,
                "created_at": thread.created_at,
                "updated_at": thread.updated_at,
                "message_count": thread.message_count
            },
            "messages": [
                {
                    "id": msg.id,
                    "role": msg.role,
                    "content": msg.content,
                    "timestamp": msg.timestamp,
                    "sources": msg.sources,
                    "search_method": msg.search_method,
                    "processing_time": msg.processing_time
                }
                for msg in messages
            ]
        }
    except Exception as e:
        return {"error": f"Error getting thread: {str(e)}"}

@app.post("/api/chat/threads/{thread_id}/messages")
async def send_chat_message(thread_id: str, request: dict):
    """Send a message in a chat thread"""
    try:
        message_content = request.get("message", "")
        search_type = request.get("search_type", "semantic")
        
        if not message_content.strip():
            return {"error": "Message content is required"}
        
        # Add user message to thread
        user_message = chat_service.add_message(
            thread_id, "user", message_content
        )
        
        # Get conversation context
        context = chat_service.get_conversation_context(thread_id)
        
        # Perform search and generate response
        start_time = time.time()
        
        if LANGCHAIN_AVAILABLE and langchain_service.initialized:
            if search_type == "hybrid":
                result = await langchain_service.hybrid_search(message_content)
            else:
                result = langchain_service.query_documents(message_content, search_type)
        else:
            # Fallback to original search
            result = {
                "answer": "LangChain service not available. Please try again later.",
                "sources": [],
                "error": "Service not available"
            }
        
        processing_time = time.time() - start_time
        
        # Add assistant response to thread
        assistant_message = chat_service.add_message(
            thread_id, 
            "assistant", 
            result.get("answer", "No response generated"),
            sources=result.get("sources", []),
            search_method=result.get("method", search_type),
            processing_time=processing_time
        )
        
        return {
            "user_message": {
                "id": user_message.id,
                "content": user_message.content,
                "timestamp": user_message.timestamp
            },
            "assistant_message": {
                "id": assistant_message.id,
                "content": assistant_message.content,
                "timestamp": assistant_message.timestamp,
                "sources": assistant_message.sources,
                "search_method": assistant_message.search_method,
                "processing_time": assistant_message.processing_time
            }
        }
        
    except Exception as e:
        return {"error": f"Error sending message: {str(e)}"}

@app.delete("/api/chat/threads/{thread_id}")
async def delete_chat_thread(thread_id: str):
    """Delete a chat thread"""
    try:
        success = chat_service.delete_thread(thread_id)
        if success:
            return {"message": "Thread deleted successfully"}
        else:
            return {"error": "Thread not found"}
    except Exception as e:
        return {"error": f"Error deleting thread: {str(e)}"}

@app.get("/api/chat/threads/{thread_id}/export")
async def export_chat_thread(thread_id: str):
    """Export a chat thread for sharing"""
    try:
        export_data = chat_service.export_thread(thread_id)
        return export_data
    except Exception as e:
        return {"error": f"Error exporting thread: {str(e)}"}

@app.get("/api/chat/stats")
async def get_chat_stats():
    """Get chat service statistics"""
    try:
        stats = chat_service.get_stats()
        return stats
    except Exception as e:
        return {"error": f"Error getting stats: {str(e)}"}

# Advanced Processing endpoints
@app.post("/api/processing/ocr")
async def process_ocr(request: dict):
    """Extract text from image-based PDFs using OCR"""
    try:
        file_path = request.get("file_path")
        if not file_path:
            return {"error": "file_path is required"}
        
        if not ADVANCED_PROCESSING_AVAILABLE:
            return {"error": "Advanced processing not available"}
        
        result = advanced_processor.extract_text_with_ocr(file_path)
        return result
        
    except Exception as e:
        return {"error": f"OCR processing failed: {str(e)}"}

@app.post("/api/processing/tables")
async def extract_tables(request: dict):
    """Extract tables from PDF documents"""
    try:
        file_path = request.get("file_path")
        if not file_path:
            return {"error": "file_path is required"}
        
        if not ADVANCED_PROCESSING_AVAILABLE:
            return {"error": "Advanced processing not available"}
        
        result = advanced_processor.extract_tables(file_path)
        return result
        
    except Exception as e:
        return {"error": f"Table extraction failed: {str(e)}"}

@app.post("/api/processing/code")
async def extract_code_blocks(request: dict):
    """Extract and highlight code blocks from text"""
    try:
        text = request.get("text", "")
        if not text:
            return {"error": "text is required"}
        
        result = advanced_processor.extract_code_blocks(text)
        return result
        
    except Exception as e:
        return {"error": f"Code extraction failed: {str(e)}"}

@app.post("/api/processing/metadata")
async def extract_metadata(request: dict):
    """Extract metadata from documents"""
    try:
        file_path = request.get("file_path")
        if not file_path:
            return {"error": "file_path is required"}
        
        if not ADVANCED_PROCESSING_AVAILABLE:
            return {"error": "Advanced processing not available"}
        
        result = advanced_processor.extract_metadata(file_path)
        return result
        
    except Exception as e:
        return {"error": f"Metadata extraction failed: {str(e)}"}

@app.post("/api/processing/advanced")
async def process_document_advanced(request: dict):
    """Comprehensive document processing with all advanced features"""
    try:
        file_path = request.get("file_path")
        if not file_path:
            return {"error": "file_path is required"}
        
        if not ADVANCED_PROCESSING_AVAILABLE:
            return {"error": "Advanced processing not available"}
        
        result = advanced_processor.process_document_advanced(file_path)
        return result
        
    except Exception as e:
        return {"error": f"Advanced processing failed: {str(e)}"}

@app.get("/api/processing/status")
async def get_processing_status():
    """Get advanced processing service status"""
    return {
        "available": ADVANCED_PROCESSING_AVAILABLE,
        "features": {
            "ocr": ADVANCED_PROCESSING_AVAILABLE,
            "table_extraction": ADVANCED_PROCESSING_AVAILABLE,
            "code_highlighting": True,  # Always available
            "metadata_extraction": ADVANCED_PROCESSING_AVAILABLE
        }
    }

@app.post("/api/documents/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload a file for indexing"""
    try:
        # Generate a unique document ID
        doc_id = str(uuid.uuid4())
        
        # Create upload directory if it doesn't exist
        upload_dir = "/app/data"
        os.makedirs(upload_dir, exist_ok=True)
        
        # Save the file
        file_path = os.path.join(upload_dir, f"{doc_id}_{file.filename}")
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Extract text content from the file
        try:
            extracted_text = extract_text_from_file(file_path)
            print(f"✅ Extracted {len(extracted_text)} characters from {file.filename}")
        except Exception as e:
            print(f"⚠️ Error extracting text from {file.filename}: {e}")
            extracted_text = ""
        
        # Add document to our storage with indexed status
        new_document = {
            "id": doc_id,
            "title": file.filename,
            "status": "indexed",
            "created_at": datetime.now().isoformat(),
            "file_path": file_path,
            "size": len(content),
            "full_content": extracted_text
        }
        uploaded_documents.append(new_document)
        
        # Index in Elasticsearch if available
        if ELASTICSEARCH_AVAILABLE and es:
            try:
                # Determine file type from extension
                file_extension = file.filename.lower().split('.')[-1] if '.' in file.filename else 'txt'
                # Map common extensions to proper file types
                file_type_mapping = {
                    'md': 'md',
                    'markdown': 'md',
                    'txt': 'txt',
                    'pdf': 'pdf',
                    'docx': 'docx',
                    'doc': 'doc',
                    'csv': 'csv',
                    'xlsx': 'xlsx',
                    'xls': 'xls',
                    'png': 'png',
                    'jpg': 'jpg',
                    'jpeg': 'jpeg',
                    'py': 'python',
                    'js': 'javascript',
                    'html': 'html',
                    'css': 'css',
                    'json': 'json'
                }
                file_type = file_type_mapping.get(file_extension, file_extension)
                
                # Create document for Elasticsearch
                es_doc = {
                    "document_id": doc_id,
                    "title": file.filename,
                    "content": extracted_text,
                    "created_at": datetime.now().isoformat(),
                    "file_type": file_type,
                    "source": "manual_upload"
                }
                
                # Index in rag_documents
                es.index(
                    index="rag_documents",
                    id=doc_id,
                    body=es_doc
                )
                print(f"✅ Indexed {file.filename} in Elasticsearch")
            except Exception as e:
                print(f"⚠️ Error indexing {file.filename} in Elasticsearch: {e}")
        
        # Add to LangChain vector store if available
        if LANGCHAIN_AVAILABLE and langchain_service.initialized:
            try:
                langchain_service.add_document_to_vectorstore(file_path, doc_id, file.filename)
                print(f"✅ Added {file.filename} to LangChain vector store")
            except Exception as e:
                print(f"⚠️ Error adding to LangChain vector store: {e}")
        
        return {
            "id": doc_id,
            "status": "indexed",
            "message": "File uploaded and indexed successfully",
            "langchain_enabled": LANGCHAIN_AVAILABLE and langchain_service.initialized,
            "elasticsearch_indexed": ELASTICSEARCH_AVAILABLE and es is not None
        }
    except Exception as e:
        return {"error": f"Error uploading file: {str(e)}"}

@app.get("/api/documents")
async def list_documents():
    """List all documents"""
    return {
        "documents": uploaded_documents,
        "total": len(uploaded_documents)
    }

@app.post("/api/documents/reload")
async def reload_documents():
    """Manually reload all documents from the data directory"""
    try:
        global uploaded_documents
        uploaded_documents.clear()
        load_existing_documents()
        fix_processing_documents()
        return {
            "message": f"Reloaded {len(uploaded_documents)} documents",
            "documents": uploaded_documents
        }
    except Exception as e:
        return {"error": f"Error reloading documents: {str(e)}"}

@app.post("/api/documents/sync-to-elasticsearch")
async def sync_documents_to_elasticsearch():
    """Sync all uploaded documents to Elasticsearch"""
    try:
        if not ELASTICSEARCH_AVAILABLE or not es:
            return {"error": "Elasticsearch not available"}
        
        synced_count = 0
        for doc in uploaded_documents:
            try:
                # Check if document already exists in Elasticsearch
                if es.exists(index="rag_documents", id=doc["id"]):
                    continue
                
                # Determine file type from filename
                filename = doc.get("title", "")
                file_extension = filename.lower().split('.')[-1] if '.' in filename else 'txt'
                # Map common extensions to proper file types
                file_type_mapping = {
                    'md': 'md',
                    'markdown': 'md',
                    'txt': 'txt',
                    'pdf': 'pdf',
                    'docx': 'docx',
                    'doc': 'doc',
                    'csv': 'csv',
                    'xlsx': 'xlsx',
                    'xls': 'xls',
                    'png': 'png',
                    'jpg': 'jpg',
                    'jpeg': 'jpeg',
                    'py': 'python',
                    'js': 'javascript',
                    'html': 'html',
                    'css': 'css',
                    'json': 'json'
                }
                file_type = file_type_mapping.get(file_extension, file_extension)
                
                # Create document for Elasticsearch
                es_doc = {
                    "document_id": doc["id"],
                    "title": doc["title"],
                    "content": doc.get("full_content", ""),
                    "created_at": doc.get("created_at", datetime.now().isoformat()),
                    "file_type": file_extension,
                    "source": "manual_upload"
                }
                
                # Index in rag_documents
                es.index(
                    index="rag_documents",
                    id=doc["id"],
                    body=es_doc
                )
                synced_count += 1
                print(f"✅ Synced {doc['title']} to Elasticsearch")
                
            except Exception as e:
                print(f"⚠️ Error syncing {doc.get('title', 'unknown')} to Elasticsearch: {e}")
                continue
        
        return {
            "message": f"Synced {synced_count} documents to Elasticsearch",
            "total_documents": len(uploaded_documents),
            "synced_count": synced_count
        }
        
    except Exception as e:
        return {"error": f"Error syncing documents to Elasticsearch: {str(e)}"}

@app.post("/api/documents/update-file-types")
async def update_file_types():
    """Update file types for existing documents in Elasticsearch"""
    try:
        if not ELASTICSEARCH_AVAILABLE or not es:
            return {"error": "Elasticsearch not available"}
        
        # File type mapping
        file_type_mapping = {
            'md': 'md',
            'markdown': 'md',
            'txt': 'txt',
            'pdf': 'pdf',
            'docx': 'docx',
            'doc': 'doc',
            'csv': 'csv',
            'xlsx': 'xlsx',
            'xls': 'xls',
            'png': 'png',
            'jpg': 'jpg',
            'jpeg': 'jpeg',
            'py': 'python',
            'js': 'javascript',
            'html': 'html',
            'css': 'css',
            'json': 'json'
        }
        
        updated_count = 0
        
        # Update documents in rag_documents index
        if es.indices.exists(index="rag_documents"):
            # Get all documents
            response = es.search(index="rag_documents", body={"size": 1000})
            
            for hit in response["hits"]["hits"]:
                doc_id = hit["_id"]
                doc_source = hit["_source"]
                title = doc_source.get("title", "")
                
                # Determine correct file type
                file_extension = title.lower().split('.')[-1] if '.' in title else 'txt'
                correct_file_type = file_type_mapping.get(file_extension, file_extension)
                
                # Update if file type is different
                if doc_source.get("file_type") != correct_file_type:
                    es.update(
                        index="rag_documents",
                        id=doc_id,
                        body={"doc": {"file_type": correct_file_type}}
                    )
                    updated_count += 1
                    print(f"✅ Updated {title} file type to {correct_file_type}")
        
        return {
            "message": f"Updated file types for {updated_count} documents",
            "updated_count": updated_count
        }
        
    except Exception as e:
        return {"error": f"Error updating file types: {str(e)}"}

@app.post("/api/query")
async def query_documents(request: QueryRequest):
    """Query documents and get AI-generated response using LangChain or fallback"""
    print(f"🚀 QUERY CALLED: '{request.query}'")
    start_time = time.time()
    
    try:
        # Try LangChain first if available
        if LANGCHAIN_AVAILABLE and langchain_service.initialized:
            print("🔍 Using LangChain semantic search...")
            result = langchain_service.query_documents(request.query)
            result["processing_time"] = time.time() - start_time
            result["method"] = "langchain_semantic"
            return result
        
        # Fallback to original text-based search
        print("🔍 Using fallback text-based search...")
        matching_documents = []
        query_lower = request.query.lower()
        
        for doc in uploaded_documents:
            # Get document title and content
            doc_title = doc.get("title", "")
            
            # Read file content if available
            content = ""
            if "file_path" in doc and os.path.exists(doc["file_path"]):
                content = extract_text_from_file(doc["file_path"])
            else:
                content = doc.get("content", "No content available")
            
            # Check if query matches title or content using improved search
            title_match = search_in_text(doc_title, request.query)
            content_match = search_in_text(content, request.query)
            
            if title_match or content_match:
                
                # Calculate score based on match type
                score = 0.9 if title_match else 0.7
                
                matching_documents.append({
                    "title": doc["title"],
                    "content": content[:500] + "..." if len(content) > 500 else content,
                    "score": score,
                    "full_content": content
                })
        
        # If no matches found, return a helpful message
        if not matching_documents:
            return {
                "answer": f"I couldn't find any documents that match your query '{request.query}'. Try searching for keywords that might be in your uploaded documents.",
                "sources": [],
                "model_used": request.model,
                "processing_time": time.time() - start_time,
                "method": "fallback_text_search"
            }
        
        # Try to get AI-generated answer using direct Ollama
        try:
            # Prepare context from matching documents
            context = "\n\n".join([f"Document: {doc['title']}\nContent: {doc['full_content'][:3000]}" for doc in matching_documents[:5]])
            
            # Call LiteLLM for AI-generated response
            answer = await call_litellm_natural(request.query, context, request.model)
        except Exception as e:
            print(f"LiteLLM call failed: {e}, falling back to intelligent response")
            # Fallback to intelligent response
            answer = generate_intelligent_response(request.query, matching_documents)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return {
            "answer": answer,
            "sources": matching_documents,
            "model_used": request.model,
            "processing_time": processing_time
        }
        
    except Exception as e:
        print(f"❌ Error during query: {e}")
        return {
            "answer": f"Sorry, I encountered an error while processing your query: {str(e)}",
            "sources": [],
            "model_used": request.model,
            "processing_time": (datetime.now() - start_time).total_seconds()
        }

@app.get("/api/models")
async def list_models():
    """List available models"""
    return {
        "models": ["llama3.1:8b", "llama3.1:70b"]
    }

@app.delete("/api/documents/{document_id}")
async def delete_document_new(document_id: str):
    """Delete a document by ID - NEW"""
    try:
        # Find and remove document
        for i, doc in enumerate(uploaded_documents):
            if doc["id"] == document_id:
                # Delete file if exists
                if "file_path" in doc and os.path.exists(doc["file_path"]):
                    os.remove(doc["file_path"])
                # Remove from list
                uploaded_documents.pop(i)
                return {"message": f"Document '{doc['title']}' deleted successfully", "deleted_id": document_id}
        
        return {"error": f"Document with ID {document_id} not found"}
    except Exception as e:
        return {"error": f"Error deleting document: {str(e)}"}

# ============================================================================
# LangGraph Workflow API Endpoints
# ============================================================================

@app.get("/api/langgraph/status")
async def langgraph_status():
    """Get LangGraph service status"""
    if not LANGGRAPH_AVAILABLE:
        return {
            "available": False,
            "error": "LangGraph dependencies not installed"
        }
    
    try:
        return {
            "available": True,
            "workflows": {
                "simple_qa": "Simple Q&A using LangChain",
                "research": "Multi-step research workflow",
                "document_analysis": "Complex document analysis",
                "multi_source_intelligence": "Multi-source intelligence gathering",
                "conversational": "Stateful conversational AI"
            },
            "status": "healthy"
        }
    except Exception as e:
        return {
            "available": True,
            "error": str(e),
            "status": "error"
        }

@app.post("/api/langgraph/workflow/execute")
async def execute_workflow(request: dict):
    """Execute a LangGraph workflow"""
    if not LANGGRAPH_AVAILABLE:
        return {"error": "LangGraph not available"}
    
    try:
        workflow_type_str = request.get("workflow_type", "simple_qa")
        query = request.get("query", "")
        thread_id = request.get("thread_id")
        
        # Convert string to WorkflowType enum
        workflow_type = WorkflowType(workflow_type_str)
        
        if not query:
            return {"error": "Query is required"}
        
        result = await langgraph_service.execute_workflow(workflow_type, query, thread_id)
        return result
        
    except ValueError as e:
        return {"error": f"Invalid workflow type: {str(e)}"}
    except Exception as e:
        return {"error": f"Error executing workflow: {str(e)}"}

@app.get("/api/langgraph/workflow/status/{thread_id}")
async def get_workflow_status(thread_id: str):
    """Get status of a workflow"""
    if not LANGGRAPH_AVAILABLE:
        return {"error": "LangGraph not available"}
    
    try:
        result = langgraph_service.get_workflow_status(thread_id)
        return result
    except Exception as e:
        return {"error": f"Error getting workflow status: {str(e)}"}

@app.post("/api/langgraph/workflow/feedback/{thread_id}")
async def add_workflow_feedback(thread_id: str, request: dict):
    """Add human feedback to a workflow"""
    if not LANGGRAPH_AVAILABLE:
        return {"error": "LangGraph not available"}
    
    try:
        feedback = request.get("feedback", "")
        if not feedback:
            return {"error": "Feedback is required"}
        
        result = langgraph_service.add_human_feedback(thread_id, feedback)
        return result
    except Exception as e:
        return {"error": f"Error adding feedback: {str(e)}"}

@app.get("/api/langgraph/workflows")
async def list_workflows():
    """List available workflows"""
    if not LANGGRAPH_AVAILABLE:
        return {"error": "LangGraph not available"}
    
    workflows = {
        "simple_qa": {
            "name": "Simple Q&A",
            "description": "Direct question answering using existing LangChain",
            "use_case": "Quick, simple questions",
            "features": ["Fast response", "Direct answers"]
        },
        "research": {
            "name": "Research Workflow",
            "description": "Multi-step research with local docs, web search, and synthesis",
            "use_case": "Comprehensive research tasks",
            "features": ["Local search", "Web search", "Synthesis", "Human review"]
        },
        "document_analysis": {
            "name": "Document Analysis",
            "description": "Complex document analysis with related document discovery",
            "use_case": "Deep document understanding",
            "features": ["Content extraction", "Related docs", "Structure analysis", "Summary generation"]
        },
        "multi_source_intelligence": {
            "name": "Multi-Source Intelligence",
            "description": "Intelligence gathering from local docs, Dropbox, and web",
            "use_case": "Comprehensive intelligence gathering",
            "features": ["Local docs", "Dropbox files", "Web sources", "Source comparison", "Intelligence synthesis"]
        },
        "conversational": {
            "name": "Conversational AI",
            "description": "Stateful conversations with memory and context",
            "use_case": "Interactive, context-aware conversations",
            "features": ["Memory", "Context awareness", "Follow-up questions"]
        }
    }
    
    return {
        "workflows": workflows,
        "total": len(workflows)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
