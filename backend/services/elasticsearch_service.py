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
        """Initialize Elasticsearch index"""
        try:
            # Check if Elasticsearch is running
            response = requests.get(f"{self.es_endpoint}/_cluster/health")
            response.raise_for_status()
            print("✅ Elasticsearch is running")
            
            # Create index if it doesn't exist
            await self._create_index()
            
        except Exception as e:
            print(f"❌ Error initializing Elasticsearch: {e}")
            raise
    
    async def _create_index(self):
        """Create Elasticsearch index with mapping"""
        try:
            # Check if index exists
            response = requests.head(f"{self.es_endpoint}/{self.index_name}")
            if response.status_code == 200:
                print(f"✅ Index {self.index_name} already exists")
                return
            
            # Create index with mapping
            mapping = {
                "mappings": {
                    "properties": {
                        "title": {"type": "text"},
                        "content": {"type": "text"},
                        "document_id": {"type": "keyword"},
                        "chunk_index": {"type": "integer"},
                        "embedding": {
                            "type": "dense_vector",
                            "dims": 384,
                            "index": True,
                            "similarity": "cosine"
                        },
                        "doc_metadata": {"type": "text"},
                        "created_at": {"type": "date"}
                    }
                }
            }
            
            response = requests.put(
                f"{self.es_endpoint}/{self.index_name}",
                json=mapping
            )
            response.raise_for_status()
            print(f"✅ Created index {self.index_name}")
            
        except Exception as e:
            print(f"❌ Error creating index: {e}")
            raise
    
    async def health_check(self):
        """Check Elasticsearch health"""
        try:
            response = requests.get(f"{self.es_endpoint}/_cluster/health")
            response.raise_for_status()
            return True
        except Exception as e:
            raise Exception(f"Elasticsearch health check failed: {e}")
    
    async def index_chunks(self, chunks: List[DocumentChunk]):
        """Index document chunks in Elasticsearch"""
        for chunk in chunks:
            await self._index_chunk(chunk)
    
    async def _index_chunk(self, chunk: DocumentChunk):
        """Index a single chunk in Elasticsearch"""
        try:
            # Prepare document for Elasticsearch
            doc = {
                "title": chunk.doc_metadata.get("document_title", ""),
                "content": chunk.content,
                "document_id": chunk.document_id,
                "chunk_index": chunk.chunk_index,
                "embedding": chunk.embedding,
                "doc_metadata": json.dumps(chunk.doc_metadata),
                "created_at": chunk.created_at.isoformat() if chunk.created_at else None
            }
            
            # Send to Elasticsearch
            response = requests.post(
                f"{self.es_endpoint}/{self.index_name}/_doc/{chunk.id}",
                json=doc
            )
            response.raise_for_status()
            
        except Exception as e:
            print(f"❌ Error indexing chunk {chunk.id}: {e}")
            raise
    
    async def search(self, query: str, embedding: List[float], max_results: int = 5) -> List[Dict[str, Any]]:
        """Search for relevant documents"""
        print(f"🔍 SEARCH METHOD CALLED: '{query}' with {len(embedding)}-dim embedding")
        try:
            print(f"🔍 Searching for: '{query}' with {len(embedding)}-dim embedding")
            # Prepare search request with text search (vector search disabled for now)
            search_request = {
                "query": {
                    "bool": {
                        "should": [
                            {
                                "match": {
                                    "content": {
                                        "query": query,
                                        "boost": 1.0
                                    }
                                }
                            },
                            {
                                "match": {
                                    "title": {
                                        "query": query,
                                        "boost": 2.0
                                    }
                                }
                            }
                        ]
                    }
                },
                "size": max_results,
                "_source": ["title", "content", "document_id", "chunk_index", "doc_metadata"]
            }
            
            # Send search request
            response = requests.post(
                f"{self.es_endpoint}/{self.index_name}/_search",
                json=search_request
            )
            if not response.ok:
                print(f"❌ Elasticsearch search error: {response.status_code} {response.text}")
                print(f"❌ Search request was: {search_request}")
                # Return empty results instead of raising exception
                return []
            response.raise_for_status()
            
            # Parse results
            results = response.json()
            hits = results.get("hits", {}).get("hits", [])
            
            formatted_results = []
            for hit in hits:
                source = hit.get("_source", {})
                formatted_results.append({
                    "id": hit.get("_id", ""),
                    "title": source.get("title", ""),
                    "content": source.get("content", ""),
                    "score": hit.get("_score", 0.0),
                    "doc_metadata": json.loads(source.get("doc_metadata", "{}"))
                })
            
            return formatted_results
            
        except Exception as e:
            print(f"❌ Error searching Elasticsearch: {e}")
            # Return empty results instead of raising to avoid breaking the API
            return []
    
    async def delete_document(self, document_id: str):
        """Delete a document from Elasticsearch"""
        try:
            # Delete all chunks for this document
            delete_request = {
                "query": {
                    "term": {
                        "document_id": document_id
                    }
                }
            }
            
            response = requests.post(
                f"{self.es_endpoint}/{self.index_name}/_delete_by_query",
                json=delete_request
            )
            response.raise_for_status()
            
            print(f"🗑️ Deleted document {document_id} from Elasticsearch")
            
        except Exception as e:
            print(f"❌ Error deleting document {document_id}: {e}")
            raise