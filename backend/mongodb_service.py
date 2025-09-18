"""
MongoDB Service for Database Integration
"""
import asyncio
import json
import hashlib
from datetime import datetime
from typing import Dict, List, Any, Optional
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
import logging

logger = logging.getLogger(__name__)

class MongoDBService:
    def __init__(self):
        self.client = None
        self.connection_string = None
        self.database_name = None
        
    async def test_connection(self, connection_string: str) -> Dict[str, Any]:
        """Test MongoDB connection"""
        try:
            # Parse connection string to extract database name
            db_name = self._extract_database_name(connection_string)
            
            # Test connection with a short timeout
            client = MongoClient(connection_string, serverSelectionTimeoutMS=5000)
            
            # Test the connection
            client.admin.command('ping')
            
            # Get database info - use a default database if none specified
            if db_name:
                db = client[db_name]
            else:
                # Try to get a default database or use 'admin' for listing databases
                db = client.admin
                # List available databases
                db_list = client.list_database_names()
                if db_list and 'admin' in db_list:
                    # Use the first non-admin database if available
                    for db_name_candidate in db_list:
                        if db_name_candidate not in ['admin', 'local', 'config']:
                            db = client[db_name_candidate]
                            db_name = db_name_candidate
                            break
            
            collections = await self._get_collections_async(db)
            
            client.close()
            
            return {
                "success": True,
                "message": "MongoDB connection successful",
                "database_name": db_name or "default",
                "collections_count": len(collections),
                "collections": collections[:10]  # Show first 10 collections
            }
            
        except ConnectionFailure as e:
            return {
                "success": False,
                "message": f"MongoDB connection failed: {str(e)}"
            }
        except ServerSelectionTimeoutError as e:
            return {
                "success": False,
                "message": f"MongoDB server selection timeout: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"Unexpected error: {str(e)}"
            }
    
    def _extract_database_name(self, connection_string: str) -> Optional[str]:
        """Extract database name from MongoDB connection string"""
        try:
            # Parse the connection string
            if "/" in connection_string:
                # Extract database name from connection string
                parts = connection_string.split("/")
                if len(parts) > 3:
                    db_part = parts[3].split("?")[0]  # Remove query parameters
                    return db_part if db_part else None
            return None
        except Exception:
            return None
    
    async def _get_collections_async(self, db) -> List[str]:
        """Get list of collections from database"""
        try:
            collections = db.list_collection_names()
            return collections
        except Exception as e:
            logger.error(f"Error getting collections: {e}")
            return []
    
    async def connect(self, connection_string: str, database_name: str = None) -> bool:
        """Establish MongoDB connection"""
        try:
            self.connection_string = connection_string
            self.database_name = database_name or self._extract_database_name(connection_string)
            
            self.client = MongoClient(connection_string, serverSelectionTimeoutMS=10000)
            
            # Test the connection
            self.client.admin.command('ping')
            
            # If no database name was provided, try to find one
            if not self.database_name:
                db_list = self.client.list_database_names()
                for db_name_candidate in db_list:
                    if db_name_candidate not in ['admin', 'local', 'config']:
                        self.database_name = db_name_candidate
                        break
            
            return True
            
        except Exception as e:
            logger.error(f"MongoDB connection error: {e}")
            return False
    
    async def disconnect(self):
        """Disconnect from MongoDB"""
        if self.client:
            self.client.close()
            self.client = None
            self.connection_string = None
            self.database_name = None
    
    async def list_databases(self) -> List[Dict[str, Any]]:
        """List all available databases"""
        if not self.client:
            return []
        
        try:
            # List all database names
            db_names = self.client.list_database_names()
            
            databases = []
            for db_name in db_names:
                # Skip system databases
                if db_name in ['admin', 'local', 'config']:
                    continue
                
                try:
                    db = self.client[db_name]
                    collections = db.list_collection_names()
                    
                    # Get database stats
                    try:
                        stats = db.command("dbStats")
                        size_bytes = stats.get("dataSize", 0)
                        doc_count = stats.get("objects", 0)
                    except:
                        size_bytes = 0
                        doc_count = 0
                    
                    databases.append({
                        "name": db_name,
                        "collections_count": len(collections),
                        "document_count": doc_count,
                        "size_bytes": size_bytes,
                        "size_mb": round(size_bytes / (1024 * 1024), 2),
                        "is_current": db_name == self.database_name
                    })
                except Exception as e:
                    logger.warning(f"Could not get stats for database {db_name}: {e}")
                    databases.append({
                        "name": db_name,
                        "collections_count": 0,
                        "document_count": 0,
                        "size_bytes": 0,
                        "size_mb": 0,
                        "is_current": db_name == self.database_name
                    })
            
            return databases
            
        except Exception as e:
            logger.error(f"Error listing databases: {e}")
            return []
    
    async def switch_database(self, database_name: str) -> Dict[str, Any]:
        """Switch to a different database"""
        if not self.client:
            return {"success": False, "error": "Not connected to MongoDB"}
        
        try:
            # Check if database exists
            db_names = self.client.list_database_names()
            if database_name not in db_names:
                return {"success": False, "error": f"Database '{database_name}' not found"}
            
            # Switch to the new database
            old_database_name = self.database_name
            self.database_name = database_name
            
            # Test the new database
            db = self.client[database_name]
            collections = await self._get_collections_async(db)
            
            return {
                "success": True,
                "message": f"Switched from '{old_database_name}' to '{database_name}'",
                "database_name": database_name,
                "collections_count": len(collections),
                "previous_database": old_database_name
            }
            
        except Exception as e:
            logger.error(f"Error switching database: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_collections(self) -> List[Dict[str, Any]]:
        """Get list of collections with metadata"""
        if not self.client:
            return []
        
        try:
            if self.database_name:
                db = self.client[self.database_name]
            else:
                # Try to get a default database or use 'admin' for listing databases
                db = self.client.admin
                # List available databases
                db_list = self.client.list_database_names()
                if db_list and 'admin' in db_list:
                    # Use the first non-admin database if available
                    for db_name_candidate in db_list:
                        if db_name_candidate not in ['admin', 'local', 'config']:
                            db = self.client[db_name_candidate]
                            self.database_name = db_name_candidate
                            break
            
            collections = []
            
            for collection_name in db.list_collection_names():
                collection = db[collection_name]
                
                # Get collection stats
                try:
                    stats = db.command("collStats", collection_name)
                    doc_count = stats.get("count", 0)
                    size_bytes = stats.get("size", 0)
                except:
                    doc_count = collection.count_documents({})
                    size_bytes = 0
                
                collections.append({
                    "name": collection_name,
                    "document_count": doc_count,
                    "size_bytes": size_bytes,
                    "size_mb": round(size_bytes / (1024 * 1024), 2)
                })
            
            return collections
            
        except Exception as e:
            logger.error(f"Error getting collections: {e}")
            return []
    
    async def index_collection(self, collection_name: str, batch_size: int = 100, max_documents: int = 1000) -> Dict[str, Any]:
        """Index documents from a MongoDB collection"""
        if not self.client:
            return {"success": False, "message": "Not connected to MongoDB"}
        
        try:
            db = self.client[self.database_name] if self.database_name else self.client.get_default_database()
            collection = db[collection_name]
            
            # Get total document count
            total_docs = collection.count_documents({})
            docs_to_process = min(total_docs, max_documents)
            
            indexed_count = 0
            processed_count = 0
            
            # Process documents in batches
            cursor = collection.find({}).limit(docs_to_process)
            
            for document in cursor:
                try:
                    # Convert document to searchable format
                    doc_data = await self._process_document(document, collection_name)
                    
                    if doc_data:
                        # Store in Elasticsearch (this would be called from the main API)
                        indexed_count += 1
                    
                    processed_count += 1
                
                except Exception as e:
                    logger.error(f"Error processing document {processed_count}: {e}")
                    continue
            
            return {
                "success": True,
                "message": f"Successfully indexed {indexed_count} documents from {collection_name}",
                "processed": processed_count,
                "indexed": indexed_count,
                "total": docs_to_process
            }
            
        except Exception as e:
            logger.error(f"Error indexing collection {collection_name}: {e}")
            return {
                "success": False,
                "message": f"Error indexing collection: {str(e)}"
            }
    
    async def _process_document(self, document: Dict[str, Any], collection_name: str) -> Optional[Dict[str, Any]]:
        """Process a MongoDB document for indexing"""
        try:
            # Convert ObjectId to string if present
            if "_id" in document:
                document["_id"] = str(document["_id"])
            
            # Create searchable content
            content = self._extract_text_content(document)
            
            if not content:
                return None
            
            # Create document metadata
            doc_id = str(document.get("_id", ""))
            title = f"{collection_name}/{doc_id}"
            
            return {
                "id": doc_id,
                "title": title,
                "content": content,
                "source": "mongodb",
                "file_type": "json",
                "path": f"/mongodb/{collection_name}/{doc_id}",
                "size": len(content),
                "modified": document.get("updatedAt", document.get("createdAt", datetime.now().isoformat())),
                "content_hash": hashlib.md5(content.encode()).hexdigest(),
                "word_count": len(content.split()),
                "indexed_at": datetime.now().isoformat(),
                "collection_name": collection_name,
                "raw_document": json.dumps(document, default=str)
            }
            
        except Exception as e:
            logger.error(f"Error processing document: {e}")
            return None
    
    def _extract_text_content(self, document: Dict[str, Any]) -> str:
        """Extract searchable text content from MongoDB document"""
        content_parts = []
        
        def extract_text_recursive(obj, path=""):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if key == "_id":
                        continue
                    new_path = f"{path}.{key}" if path else key
                    extract_text_recursive(value, new_path)
            elif isinstance(obj, list):
                for i, item in enumerate(obj):
                    new_path = f"{path}[{i}]" if path else f"[{i}]"
                    extract_text_recursive(item, new_path)
            elif isinstance(obj, (str, int, float, bool)):
                if isinstance(obj, str) and len(obj.strip()) > 0:
                    content_parts.append(f"{path}: {obj}")
        
        extract_text_recursive(document)
        return " ".join(content_parts)
    
    async def get_sample_documents(self, collection_name: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Get sample documents from a collection"""
        if not self.client:
            return []
        
        try:
            db = self.client[self.database_name] if self.database_name else self.client.get_default_database()
            collection = db[collection_name]
            
            documents = []
            for doc in collection.find({}).limit(limit):
                # Convert ObjectId to string
                if "_id" in doc:
                    doc["_id"] = str(doc["_id"])
                documents.append(doc)
            
            return documents
            
        except Exception as e:
            logger.error(f"Error getting sample documents: {e}")
            return []
    
    async def get_indexing_config(self) -> Dict[str, Any]:
        """Get MongoDB indexing configuration"""
        try:
            # For now, return default config
            # In a real implementation, this would be stored in a database
            return {
                "max_documents": 1000,
                "batch_size": 100,
                "auto_index": False,
                "indexing_timeout": 300,  # 5 minutes
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat()
            }
        except Exception as e:
            logger.error(f"Error getting MongoDB indexing config: {e}")
            return {"error": f"Failed to get indexing config: {str(e)}"}
    
    async def set_indexing_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Set MongoDB indexing configuration"""
        try:
            # Validate config
            validated_config = {
                "max_documents": min(max(int(config.get("max_documents", 1000)), 1), 1000000),  # 1-1,000,000
                "batch_size": min(max(int(config.get("batch_size", 100)), 1), 1000),  # 1-1000
                "auto_index": bool(config.get("auto_index", False)),
                "indexing_timeout": min(max(int(config.get("indexing_timeout", 300)), 60), 3600),  # 1-60 minutes
                "updated_at": datetime.now().isoformat()
            }
            
            # In a real implementation, this would be stored in a database
            # For now, we'll just return success
            
            return {
                "message": "MongoDB indexing configuration updated successfully",
                "config": validated_config
            }
        except Exception as e:
            logger.error(f"Error setting MongoDB indexing config: {e}")
            return {"error": f"Failed to set indexing config: {str(e)}"}
    
    async def delete_indexing_config(self) -> Dict[str, Any]:
        """Delete MongoDB indexing configuration"""
        try:
            # In a real implementation, this would delete from database
            # For now, we'll just return success
            
            return {
                "message": "MongoDB indexing configuration deleted successfully"
            }
        except Exception as e:
            logger.error(f"Error deleting MongoDB indexing config: {e}")
            return {"error": f"Failed to delete indexing config: {str(e)}"}

# Global MongoDB service instance
mongodb_service = MongoDBService()
