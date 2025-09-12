"""
Elasticsearch service for vector search and document indexing
"""

import json
import requests
from typing import List, Dict, Any, Optional
import os

from models.document import DocumentChunk

class ElasticsearchService:
    """Service for Elasticsearch operations"""
    
    def __init__(self):
        self.es_endpoint = os.getenv("ELASTICSEARCH_URL", "http://localhost:9200")
        self.index_name = "rag_documents"
    
    async def initialize(self):
        """Initialize Vespa application"""
        try:
            # Check if Vespa is running
            response = requests.get(f"{self.vespa_endpoint}/ApplicationStatus")
            response.raise_for_status()
            print("✅ Vespa is running")
            
            # Deploy application configuration
            await self._deploy_application()
            
        except Exception as e:
            print(f"❌ Error initializing Vespa: {e}")
            raise
    
    async def _deploy_application(self):
        """Deploy Vespa application configuration"""
        # This would typically involve deploying schemas and services
        # For now, we'll assume the application is already configured
        pass
    
    async def health_check(self):
        """Check Vespa health"""
        try:
            response = requests.get(f"{self.vespa_endpoint}/ApplicationStatus")
            response.raise_for_status()
            return True
        except Exception as e:
            raise Exception(f"Vespa health check failed: {e}")
    
    async def index_chunks(self, chunks: List[DocumentChunk]):
        """Index document chunks in Vespa"""
        for chunk in chunks:
            await self._index_chunk(chunk)
    
    async def _index_chunk(self, chunk: DocumentChunk):
        """Index a single chunk in Vespa"""
        try:
            # Prepare document for Vespa
            vespa_doc = {
                "id": f"id:rag:document::{chunk.id}",
                "fields": {
                    "title": chunk.metadata.get("document_title", ""),
                    "content": chunk.content,
                    "document_id": chunk.document_id,
                    "chunk_index": chunk.chunk_index,
                    "embedding": chunk.embedding,
                    "metadata": json.dumps(chunk.metadata)
                }
            }
            
            # Send to Vespa
            url = f"{self.vespa_endpoint}/document/v1/rag/document/docid/{chunk.id}"
            response = requests.post(url, json=vespa_doc)
            response.raise_for_status()
            
        except Exception as e:
            print(f"❌ Error indexing chunk {chunk.id}: {e}")
            raise
    
    async def search(self, query: str, embedding: List[float], max_results: int = 5) -> List[Dict[str, Any]]:
        """Search for relevant documents"""
        try:
            # Prepare search request
            search_request = {
                "yql": "select * from sources * where userQuery()",
                "query": query,
                "hits": max_results,
                "ranking": "semantic",
                "input.query(embedding)": embedding
            }
            
            # Send search request
            url = f"{self.vespa_endpoint}/search/"
            response = requests.post(url, json=search_request)
            response.raise_for_status()
            
            # Parse results
            results = response.json()
            hits = results.get("root", {}).get("children", [])
            
            formatted_results = []
            for hit in hits:
                fields = hit.get("fields", {})
                formatted_results.append({
                    "id": hit.get("id", ""),
                    "title": fields.get("title", ""),
                    "content": fields.get("content", ""),
                    "score": hit.get("relevance", 0.0),
                    "metadata": json.loads(fields.get("metadata", "{}"))
                })
            
            return formatted_results
            
        except Exception as e:
            print(f"❌ Error searching Vespa: {e}")
            # Return empty results instead of raising to avoid breaking the API
            return []
    
    async def delete_document(self, document_id: str):
        """Delete a document from Vespa"""
        try:
            # This would require implementing document deletion
            # For now, we'll just log the request
            print(f"🗑️ Delete document {document_id} from Vespa")
        except Exception as e:
            print(f"❌ Error deleting document {document_id}: {e}")
            raise
