"""
MongoDB integration endpoints
"""
import logging
import time
import asyncio
from fastapi import APIRouter, HTTPException
from typing import Dict, Any
from datetime import datetime

from mongodb_service import mongodb_service
from config_database import config_db
from langchain_service import langchain_service
from elasticsearch import Elasticsearch

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api/mongodb", tags=["mongodb"])

# Import progress tracker from system module
from .system import progress_tracker_global

# Service availability flags
CONFIG_DB_AVAILABLE = True
LANGCHAIN_AVAILABLE = True
ELASTICSEARCH_AVAILABLE = True

# Elasticsearch connection
try:
    es = Elasticsearch([{"host": "elasticsearch", "port": 9200}])
except Exception:
    es = None

@router.post("/test-connection")
async def test_mongodb_connection(request: Dict[str, Any]):
    """Test MongoDB connection with provided credentials"""
    try:
        connection_string = request.get("connection_string")
        database_name = request.get("database_name")
        
        if not connection_string:
            return {"error": "Connection string is required"}
        
        # Test connection
        success = await mongodb_service.connect(connection_string, database_name)
        
        if success:
            return {"success": True, "message": "MongoDB connection successful"}
        else:
            return {"success": False, "error": "Failed to connect to MongoDB"}
            
    except Exception as e:
        logger.error(f"Error testing MongoDB connection: {e}")
        return {"error": f"Connection test failed: {str(e)}"}

@router.post("/configure")
async def configure_mongodb(request: Dict[str, Any]):
    """Configure MongoDB connection"""
    try:
        connection_string = request.get("connection_string")
        database_name = request.get("database_name")
        
        if not connection_string:
            return {"error": "Connection string is required"}
        
        # Save configuration
        config = {
            "connection_string": connection_string,
            "database_name": database_name,
            "configured_at": datetime.now().isoformat(),
            "status": "configured"
        }
        
        # Store in config database
        if CONFIG_DB_AVAILABLE:
            await config_db.set_config("mongodb", config)
        
        # Test connection
        success = await mongodb_service.connect(connection_string, database_name)
        
        if success:
            return {
                "success": True, 
                "message": "MongoDB configured and connected successfully",
                "config": config
            }
        else:
            return {"success": False, "error": "Configuration saved but connection failed"}
            
    except Exception as e:
        logger.error(f"Error configuring MongoDB: {e}")
        return {"error": f"Configuration failed: {str(e)}"}

@router.get("/config")
async def get_mongodb_config():
    """Get current MongoDB configuration"""
    try:
        if CONFIG_DB_AVAILABLE:
            config = await config_db.get_config("mongodb")
            if config:
                return {
                    "success": True,
                    "config": config
                }
        
        return {
            "success": False,
            "message": "No MongoDB configuration found"
        }
        
    except Exception as e:
        logger.error(f"Error getting MongoDB config: {e}")
        return {"error": f"Failed to get configuration: {str(e)}"}

@router.post("/connect")
async def connect_mongodb():
    """Connect to MongoDB using saved configuration"""
    try:
        if CONFIG_DB_AVAILABLE:
            config = await config_db.get_config("mongodb")
            if not config:
                return {"error": "No MongoDB configuration found"}
            
            connection_string = config.get("connection_string")
            database_name = config.get("database_name")
            
            if not connection_string:
                return {"error": "Invalid MongoDB configuration"}
            
            success = await mongodb_service.connect(connection_string, database_name)
            
            if success:
                return {
                    "success": True,
                    "message": "Connected to MongoDB successfully",
                    "database": database_name
                }
            else:
                return {"error": "Failed to connect to MongoDB"}
        else:
            return {"error": "Configuration database not available"}
            
    except Exception as e:
        logger.error(f"Error connecting to MongoDB: {e}")
        return {"error": f"Connection failed: {str(e)}"}

@router.get("/collections")
async def get_mongodb_collections():
    """Get MongoDB collections for the current database"""
    try:
        if not mongodb_service.client:
            return {"error": "MongoDB not connected"}
        
        collections = await mongodb_service.get_collections()
        return {"success": True, "collections": collections}
        
    except Exception as e:
        logger.error(f"Error getting MongoDB collections: {e}")
        return {"error": f"Failed to get collections: {str(e)}"}

@router.get("/databases")
async def list_mongodb_databases():
    """List available MongoDB databases"""
    try:
        if not mongodb_service.client:
            return {"error": "MongoDB not connected"}
        
        databases = await mongodb_service.list_databases()
        return {"success": True, "databases": databases}
        
    except Exception as e:
        logger.error(f"Error listing MongoDB databases: {e}")
        return {"error": f"Failed to list databases: {str(e)}"}

@router.post("/switch-database")
async def switch_mongodb_database(request: Dict[str, Any]):
    """Switch to a different MongoDB database"""
    try:
        database_name = request.get("database_name")
        
        if not database_name:
            return {"error": "Database name is required"}
        
        if not mongodb_service.client:
            return {"error": "MongoDB not connected"}
        
        # Switch database
        mongodb_service.database_name = database_name
        
        # Get collections for the new database
        collections = await mongodb_service.get_collections()
        
        return {
            "success": True,
            "message": f"Switched to database: {database_name}",
            "database": database_name,
            "collections": collections
        }
        
    except Exception as e:
        logger.error(f"Error switching MongoDB database: {e}")
        return {"error": f"Failed to switch database: {str(e)}"}

@router.get("/collections/{collection_name}/sample")
async def get_mongodb_sample_documents(collection_name: str, limit: int = 5):
    """Get sample documents from a MongoDB collection"""
    try:
        if not mongodb_service.client:
            return {"error": "MongoDB not connected"}
        
        samples = await mongodb_service.get_sample_documents(collection_name, limit)
        return {"success": True, "samples": samples}
        
    except Exception as e:
        logger.error(f"Error getting sample documents: {e}")
        return {"error": f"Failed to get sample documents: {str(e)}"}

@router.post("/index-collection")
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
                    "message": f"Processing document {processed_count}/{total_docs}: {str(document.get('_id', 'unknown'))}",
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
                error_msg = f"Error indexing document {str(document.get('_id', 'unknown'))}: {str(e)}"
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

@router.delete("/config")
async def delete_mongodb_config():
    """Delete MongoDB configuration"""
    try:
        if CONFIG_DB_AVAILABLE:
            await config_db.delete_config("mongodb")
            return {"success": True, "message": "MongoDB configuration deleted"}
        else:
            return {"error": "Configuration database not available"}
            
    except Exception as e:
        logger.error(f"Error deleting MongoDB config: {e}")
        return {"error": f"Failed to delete configuration: {str(e)}"}

@router.get("/collections/indexing-status")
async def get_collections_indexing_status():
    """Get indexing status of MongoDB collections"""
    try:
        if not ELASTICSEARCH_AVAILABLE or not es:
            return {"error": "Elasticsearch not available"}
        
        # Get all MongoDB documents from Elasticsearch
        query = {
            "query": {
                "bool": {
                    "must": [
                        {"term": {"source": "mongodb"}}
                    ]
                }
            },
            "aggs": {
                "by_collection": {
                    "terms": {
                        "field": "collection_name.keyword",
                        "size": 100
                    }
                }
            },
            "size": 0
        }
        
        response = es.search(index="documents", body=query)
        
        collections_status = []
        if "aggregations" in response and "by_collection" in response["aggregations"]:
            for bucket in response["aggregations"]["by_collection"]["buckets"]:
                collection_name = bucket["key"]
                indexed_count = bucket["doc_count"]
                
                collections_status.append({
                    "collection_name": collection_name,
                    "indexed_documents": indexed_count,
                    "status": "indexed" if indexed_count > 0 else "not_indexed"
                })
        
        return {
            "success": True,
            "collections": collections_status,
            "total_indexed": sum(c["indexed_documents"] for c in collections_status)
        }
        
    except Exception as e:
        logger.error(f"Error getting collections indexing status: {e}")
        return {"error": f"Failed to get indexing status: {str(e)}"}

@router.get("/indexing-config")
async def get_mongodb_indexing_config():
    """Get MongoDB indexing configuration"""
    try:
        # Get indexing config from database
        config = await mongodb_service.get_indexing_config()
        return config
    except Exception as e:
        logger.error(f"Error getting MongoDB indexing config: {e}")
        return {"error": f"Failed to get MongoDB indexing config: {str(e)}"}

@router.post("/indexing-config")
async def set_mongodb_indexing_config(request: dict):
    """Set MongoDB indexing configuration"""
    try:
        config = request.get("config", {})
        result = await mongodb_service.set_indexing_config(config)
        return result
    except Exception as e:
        logger.error(f"Error setting MongoDB indexing config: {e}")
        return {"error": f"Failed to set MongoDB indexing config: {str(e)}"}

@router.delete("/indexing-config")
async def delete_mongodb_indexing_config():
    """Delete MongoDB indexing configuration"""
    try:
        result = await mongodb_service.delete_indexing_config()
        return result
    except Exception as e:
        logger.error(f"Error deleting MongoDB indexing config: {e}")
        return {"error": f"Failed to delete MongoDB indexing config: {str(e)}"}
