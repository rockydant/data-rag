"""
Embedding service for generating text embeddings
"""

import requests
import json
from typing import List
import os
from sentence_transformers import SentenceTransformer

class EmbeddingService:
    """Service for generating text embeddings"""
    
    def __init__(self):
        self.llm_api_base = os.getenv("LLM_API_BASE", "http://localhost:4000")
        self.llm_api_key = os.getenv("LLM_API_KEY", "dummy")
        
        # Initialize local embedding model as fallback
        try:
            self.local_model = SentenceTransformer('all-MiniLM-L6-v2')
            print("✅ Local embedding model loaded")
        except Exception as e:
            print(f"⚠️ Could not load local embedding model: {e}")
            self.local_model = None
    
    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text"""
        # Use local model directly (more reliable)
        if self.local_model:
            return await self._generate_embedding_local(text)
        else:
            # Try LiteLLM as fallback
            try:
                return await self._generate_embedding_via_litellm(text)
            except Exception as e:
                print(f"⚠️ LiteLLM embedding failed: {e}")
                # Return dummy embedding as last resort
                return [0.0] * 384
    
    async def _generate_embedding_via_litellm(self, text: str) -> List[float]:
        """Generate embedding via LiteLLM"""
        try:
            request_data = {
                "model": "text-embedding-ada-002",  # This might not work with Ollama
                "input": text
            }
            
            response = requests.post(
                f"{self.llm_api_base}/v1/embeddings",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.llm_api_key}"
                },
                json=request_data
            )
            response.raise_for_status()
            
            data = response.json()
            return data["data"][0]["embedding"]
            
        except Exception as e:
            raise Exception(f"LiteLLM embedding failed: {e}")
    
    async def _generate_embedding_local(self, text: str) -> List[float]:
        """Generate embedding using local model"""
        try:
            if self.local_model:
                embedding = self.local_model.encode(text)
                return embedding.tolist()
            else:
                raise Exception("Local model not available")
        except Exception as e:
            raise Exception(f"Local embedding failed: {e}")
    
    def batch_generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts"""
        embeddings = []
        for text in texts:
            embedding = self.generate_embedding(text)
            embeddings.append(embedding)
        return embeddings
