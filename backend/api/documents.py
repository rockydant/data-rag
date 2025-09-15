"""
Document management endpoints
"""
import logging
import os
import json
import hashlib
from typing import List, Dict, Any
from fastapi import APIRouter, UploadFile, File, HTTPException
from datetime import datetime

from storage import uploaded_documents
from file_processor import file_processor
from langchain_service import langchain_service
from elasticsearch import Elasticsearch

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api/documents", tags=["documents"])

# Service availability flags
LANGCHAIN_AVAILABLE = True
ELASTICSEARCH_AVAILABLE = True

# Elasticsearch connection
try:
    es = Elasticsearch([{"host": "elasticsearch", "port": 9200, "scheme": "http"}])
except Exception as e:
    logger.warning(f"Elasticsearch connection failed: {e}")
    es = None

@router.get("/indexed")
async def list_indexed_documents(
    skip: int = 0,
    limit: int = 100,
    source: str = None,
    file_type: str = None,
    search: str = None
):
    """List indexed documents with filtering and pagination"""
    try:
        # Use the working /api/documents endpoint as a fallback
        # This returns documents from the working endpoint and transforms them
        response = {
            "documents": [],
            "total": 0
        }
        
        # Get documents from the working endpoint
        if ELASTICSEARCH_AVAILABLE and es:
            try:
                # Try to get documents from both indices
                query = {
                    "query": {"match_all": {}},
                    "size": limit
                }
                
                # Try rag_documents first (Dropbox files)
                try:
                    response1 = es.search(index="rag_documents", body=query)
                    for hit in response1["hits"]["hits"]:
                        doc = hit["_source"]
                        doc["id"] = hit["_id"]
                        doc["source"] = doc.get("source", "dropbox")
                        if "created_at" in doc:
                            doc["indexed_at"] = doc["created_at"]
                        response["documents"].append(doc)
                except:
                    pass
                
                # Try documents index (manual uploads)  
                try:
                    response2 = es.search(index="documents", body=query)
                    for hit in response2["hits"]["hits"]:
                        doc = hit["_source"]
                        doc["id"] = hit["_id"]
                        doc["source"] = doc.get("source", "upload")
                        if "indexed_at" not in doc:
                            doc["indexed_at"] = doc.get("uploaded_at", "")
                        response["documents"].append(doc)
                except:
                    pass
                    
            except Exception as e:
                logger.warning(f"Elasticsearch query failed: {e}")
                # Fallback to in-memory documents
                for i, doc_data in enumerate(uploaded_documents):
                    doc = doc_data.copy()
                    doc["id"] = f"doc_{i}"
                    doc["source"] = "upload"
                    response["documents"].append(doc)
        
        documents = response["documents"]
        total = len(documents)
        
        # Generate statistics from the documents we got
        sources = {}
        file_types = {}
        for doc in documents:
            source = doc.get("source", "unknown")
            file_type = doc.get("file_type", "unknown")
            sources[source] = sources.get(source, 0) + 1
            file_types[file_type] = file_types.get(file_type, 0) + 1
        
        statistics = {
            "total_documents": total,
            "by_source": [{"key": k, "doc_count": v} for k, v in sources.items()],
            "by_file_type": [{"key": k, "doc_count": v} for k, v in file_types.items()]
        }
        
        return {
            "success": True,
            "documents": documents,
            "total_count": total,
            "pagination": {
                "skip": skip,
                "limit": limit,
                "total": total,
                "has_more": skip + limit < total
            },
            "statistics": statistics
        }
        
    except Exception as e:
        logger.error(f"Error listing indexed documents: {e}")
        return {"error": f"Error listing indexed documents: {str(e)}"}

@router.get("/{document_id}")
async def get_document_details(document_id: str):
    """Get detailed information about a specific document"""
    try:
        if not ELASTICSEARCH_AVAILABLE or not es:
            return {"error": "Elasticsearch not available"}
        
        # Get document from Elasticsearch
        response = es.get(index="documents", id=document_id)
        document = response["_source"]
        document["id"] = response["_id"]
        
        return {
            "success": True,
            "document": document
        }
        
    except Exception as e:
        logger.error(f"Error getting document details: {e}")
        return {"error": f"Failed to get document: {str(e)}"}

@router.delete("/{document_id}")
async def delete_indexed_document(document_id: str):
    """Delete an indexed document"""
    try:
        if not ELASTICSEARCH_AVAILABLE or not es:
            return {"error": "Elasticsearch not available"}
        
        # Delete from Elasticsearch
        es.delete(index="documents", id=document_id)
        
        # Also remove from LangChain vector store if available
        if LANGCHAIN_AVAILABLE and langchain_service:
            try:
                langchain_service.remove_document_from_vectorstore(document_id)
            except Exception as e:
                logger.warning(f"Could not remove document from LangChain vector store: {e}")
        
        return {
            "success": True,
            "message": f"Document {document_id} deleted successfully"
        }
        
    except Exception as e:
        logger.error(f"Error deleting document: {e}")
        return {"error": f"Failed to delete document: {str(e)}"}

@router.get("/stats")
async def get_indexing_statistics():
    """Get comprehensive indexing statistics"""
    try:
        if not ELASTICSEARCH_AVAILABLE or not es:
            return {"error": "Elasticsearch not available"}
        
        # Get overall statistics
        stats_query = {
            "query": {"match_all": {}},
            "aggs": {
                "by_source": {
                    "terms": {"field": "source.keyword", "size": 100}
                },
                "by_file_type": {
                    "terms": {"field": "file_type.keyword", "size": 100}
                },
                "total_size": {
                    "sum": {"field": "file_size"}
                },
                "avg_size": {
                    "avg": {"field": "file_size"}
                },
                "date_histogram": {
                    "date_histogram": {
                        "field": "indexed_at",
                        "calendar_interval": "day",
                        "min_doc_count": 1
                    }
                }
            },
            "size": 0
        }
        
        response = es.search(index="documents", body=stats_query)
        
        statistics = {
            "total_documents": response["hits"]["total"]["value"],
            "by_source": response["aggregations"]["by_source"]["buckets"],
            "by_file_type": response["aggregations"]["by_file_type"]["buckets"],
            "total_size": response["aggregations"]["total_size"]["value"],
            "avg_size": response["aggregations"]["avg_size"]["value"],
            "indexing_timeline": response["aggregations"]["date_histogram"]["buckets"]
        }
        
        return {
            "success": True,
            "statistics": statistics
        }
        
    except Exception as e:
        logger.error(f"Error getting indexing statistics: {e}")
        return {"error": f"Failed to get statistics: {str(e)}"}

@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload and process a document file"""
    try:
        # Validate file
        if not file.filename:
            raise HTTPException(status_code=400, detail="No filename provided")
        
        # Check file size (limit to 50MB)
        file_size = 0
        content = await file.read()
        file_size = len(content)
        
        if file_size > 50 * 1024 * 1024:  # 50MB
            raise HTTPException(status_code=413, detail="File too large (max 50MB)")
        
        # Generate unique document ID
        file_hash = hashlib.md5(content).hexdigest()
        document_id = f"{file_hash}_{int(datetime.now().timestamp())}"
        
        # Save file to storage
        file_path = f"/app/data/{document_id}_{file.filename}"
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        with open(file_path, "wb") as f:
            f.write(content)
        
        # Process file
        try:
            processed_data = file_processor.process_file(file_path, file.filename)
            
            if not processed_data:
                raise HTTPException(status_code=400, detail="Failed to process file")
            
            # Add metadata
            processed_data.update({
                "id": document_id,
                "filename": file.filename,
                "file_path": file_path,
                "file_size": file_size,
                "file_type": processed_data.get("file_type", "unknown"),
                "source": "upload",
                "indexed_at": datetime.now().isoformat(),
                "uploaded_at": datetime.now().isoformat()
            })
            
            # Index in Elasticsearch
            if ELASTICSEARCH_AVAILABLE and es:
                es.index(
                    index="documents",
                    id=document_id,
                    body=processed_data
                )
            
            # Add to LangChain vector store
            if LANGCHAIN_AVAILABLE and langchain_service:
                try:
                    langchain_service.add_document_to_vectorstore(
                        file_path, 
                        document_id, 
                        processed_data.get("title", file.filename)
                    )
                except Exception as e:
                    logger.warning(f"Could not add document to LangChain vector store: {e}")
            
            # Store in memory
            uploaded_documents[document_id] = processed_data
            
            return {
                "success": True,
                "message": f"File {file.filename} uploaded and processed successfully",
                "document_id": document_id,
                "file_info": {
                    "filename": file.filename,
                    "size": file_size,
                    "type": processed_data.get("file_type", "unknown"),
                    "title": processed_data.get("title", file.filename)
                }
            }
            
        except Exception as e:
            # Clean up file if processing failed
            if os.path.exists(file_path):
                os.remove(file_path)
            raise HTTPException(status_code=400, detail=f"File processing failed: {str(e)}")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading file: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@router.get("")
async def list_documents():
    """List all documents from Elasticsearch"""
    try:
        documents = []
        
        if ELASTICSEARCH_AVAILABLE and es:
            try:
                # Query both indices for all documents
                query = {
                    "query": {"match_all": {}},
                    "size": 1000  # Get more documents
                }
                
                # Get documents from rag_documents index (Dropbox files)
                try:
                    response1 = es.search(index="rag_documents", body=query)
                    for hit in response1["hits"]["hits"]:
                        doc = hit["_source"]
                        doc["id"] = hit["_id"]
                        doc["source"] = doc.get("source", "dropbox")
                        if "created_at" in doc:
                            doc["indexed_at"] = doc["created_at"]
                        documents.append(doc)
                except Exception as e:
                    logger.warning(f"Error querying rag_documents: {e}")
                
                # Get documents from documents index (MongoDB files)
                try:
                    response2 = es.search(index="documents", body=query)
                    for hit in response2["hits"]["hits"]:
                        doc = hit["_source"]
                        doc["id"] = hit["_id"]
                        doc["source"] = doc.get("source", "mongodb")
                        if "indexed_at" not in doc:
                            doc["indexed_at"] = doc.get("modified", "")
                        documents.append(doc)
                except Exception as e:
                    logger.warning(f"Error querying documents: {e}")
                    
            except Exception as e:
                logger.warning(f"Elasticsearch query failed: {e}")
                # Fallback to in-memory documents
                documents = uploaded_documents
        
        return {
            "success": True,
            "documents": documents,
            "count": len(documents)
        }
    except Exception as e:
        logger.error(f"Error listing documents: {e}")
        return {"error": f"Failed to list documents: {str(e)}"}

@router.post("/reload")
async def reload_documents():
    """Reload all documents from storage"""
    try:
        # Clear existing documents
        uploaded_documents.clear()
        
        # Reload from storage
        data_dir = "/app/data"
        if os.path.exists(data_dir):
            for filename in os.listdir(data_dir):
                file_path = os.path.join(data_dir, filename)
                if os.path.isfile(file_path):
                    try:
                        processed_data = file_processor.process_file(file_path, filename)
                        if processed_data:
                            # Generate document ID from filename
                            document_id = hashlib.md5(filename.encode()).hexdigest()
                            processed_data["id"] = document_id
                            processed_data["filename"] = filename
                            processed_data["file_path"] = file_path
                            uploaded_documents[document_id] = processed_data
                    except Exception as e:
                        logger.warning(f"Could not process file {filename}: {e}")
        
        return {
            "success": True,
            "message": f"Reloaded {len(uploaded_documents)} documents",
            "count": len(uploaded_documents)
        }
        
    except Exception as e:
        logger.error(f"Error reloading documents: {e}")
        return {"error": f"Failed to reload documents: {str(e)}"}

@router.post("/sync-to-elasticsearch")
async def sync_documents_to_elasticsearch():
    """Sync all documents to Elasticsearch"""
    try:
        if not ELASTICSEARCH_AVAILABLE or not es:
            return {"error": "Elasticsearch not available"}
        
        synced_count = 0
        errors = []
        
        for i, document_data in enumerate(uploaded_documents):
            try:
                # Add metadata
                document_data.update({
                    "id": f"doc_{i}",
                    "source": "upload",
                    "indexed_at": datetime.now().isoformat()
                })
                
                # Index in Elasticsearch
                es.index(
                    index="documents",
                    id=document_id,
                    body=document_data
                )
                
                synced_count += 1
                
            except Exception as e:
                error_msg = f"Failed to sync document {document_id}: {str(e)}"
                errors.append(error_msg)
                logger.error(error_msg)
        
        return {
            "success": True,
            "message": f"Synced {synced_count} documents to Elasticsearch",
            "synced_count": synced_count,
            "errors": errors
        }
        
    except Exception as e:
        logger.error(f"Error syncing documents to Elasticsearch: {e}")
        return {"error": f"Failed to sync documents: {str(e)}"}

@router.post("/update-file-types")
async def update_file_types():
    """Update file type information for all documents"""
    try:
        updated_count = 0
        
        for i, document_data in enumerate(uploaded_documents):
            try:
                file_path = document_data.get("file_path")
                if file_path and os.path.exists(file_path):
                    # Re-process file to get updated file type
                    processed_data = file_processor.process_file(file_path, document_data.get("filename", ""))
                    if processed_data:
                        # Update file type
                        document_data["file_type"] = processed_data.get("file_type", "unknown")
                        document_data["content_type"] = processed_data.get("content_type", "unknown")
                        updated_count += 1
                        
            except Exception as e:
                logger.warning(f"Could not update file type for {document_id}: {e}")
        
        return {
            "success": True,
            "message": f"Updated file types for {updated_count} documents",
            "updated_count": updated_count
        }
        
    except Exception as e:
        logger.error(f"Error updating file types: {e}")
        return {"error": f"Failed to update file types: {str(e)}"}

@router.delete("/{document_id}")
async def delete_document_new(document_id: str):
    """Delete a document (new implementation)"""
    try:
        # Remove from memory
        if document_id in uploaded_documents:
            del uploaded_documents[document_id]
        
        # Remove from Elasticsearch
        if ELASTICSEARCH_AVAILABLE and es:
            try:
                es.delete(index="documents", id=document_id)
            except Exception as e:
                logger.warning(f"Could not delete document from Elasticsearch: {e}")
        
        # Remove from LangChain vector store
        if LANGCHAIN_AVAILABLE and langchain_service:
            try:
                langchain_service.remove_document_from_vectorstore(document_id)
            except Exception as e:
                logger.warning(f"Could not remove document from LangChain vector store: {e}")
        
        return {
            "success": True,
            "message": f"Document {document_id} deleted successfully"
        }
        
    except Exception as e:
        logger.error(f"Error deleting document: {e}")
        return {"error": f"Failed to delete document: {str(e)}"}
