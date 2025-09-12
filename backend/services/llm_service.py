"""
LLM service for interacting with LiteLLM/Ollama
"""

import requests
import json
from typing import List, Dict, Any, Optional
import os

class LLMService:
    """Service for LLM operations via LiteLLM"""
    
    def __init__(self):
        self.llm_api_base = os.getenv("LLM_API_BASE", "http://localhost:4000")
        self.llm_api_key = os.getenv("LLM_API_KEY", "dummy")
        self.default_model = os.getenv("DEFAULT_MODEL", "llama3.1:8b")
    
    async def health_check(self):
        """Check LiteLLM health"""
        try:
            response = requests.get(f"{self.llm_api_base}/health")
            response.raise_for_status()
            return True
        except Exception as e:
            raise Exception(f"LiteLLM health check failed: {e}")
    
    async def list_models(self) -> List[Dict[str, Any]]:
        """List available models"""
        try:
            response = requests.get(f"{self.llm_api_base}/v1/models")
            response.raise_for_status()
            
            data = response.json()
            models = []
            for model in data.get("data", []):
                models.append({
                    "id": model.get("id"),
                    "object": model.get("object"),
                    "created": model.get("created"),
                    "owned_by": model.get("owned_by", "ollama")
                })
            
            return models
            
        except Exception as e:
            print(f"❌ Error listing models: {e}")
            return []
    
    async def generate_response(
        self, 
        query: str, 
        context: str, 
        model: str = None
    ) -> str:
        """Generate response using LLM"""
        if model is None:
            model = self.default_model
        
        try:
            # Prepare the prompt
            prompt = self._create_rag_prompt(query, context)
            
            # Prepare request
            request_data = {
                "model": model,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a helpful assistant that answers questions based on the provided context. Use only the information from the context to answer questions. If the context doesn't contain enough information to answer the question, say so."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "max_tokens": 1000,
                "temperature": 0.7
            }
            
            # Send request to LiteLLM
            response = requests.post(
                f"{self.llm_api_base}/v1/chat/completions",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.llm_api_key}"
                },
                json=request_data
            )
            response.raise_for_status()
            
            # Parse response
            data = response.json()
            answer = data["choices"][0]["message"]["content"]
            
            return answer.strip()
            
        except Exception as e:
            print(f"❌ Error generating response: {e}")
            return f"I apologize, but I encountered an error while generating a response: {str(e)}"
    
    def _create_rag_prompt(self, query: str, context: str) -> str:
        """Create a RAG prompt with context"""
        return f"""Based on the following context, please answer the question.

Context:
{context}

Question: {query}

Please provide a comprehensive answer based on the context above. If the context doesn't contain enough information to fully answer the question, please indicate what information is missing."""
    
    async def generate_embedding(self, text: str, model: str = "text-embedding-ada-002") -> List[float]:
        """Generate embedding for text"""
        try:
            request_data = {
                "model": model,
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
            print(f"❌ Error generating embedding: {e}")
            # Return a dummy embedding if the service fails
            return [0.0] * 384  # Common embedding dimension
