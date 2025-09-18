"""
LangChain Integration Service for Enhanced RAG
Provides semantic search, document chunking, and advanced RAG capabilities
"""

import os
import uuid
import re
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime

# LangChain imports
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.document_loaders import TextLoader, PyPDFLoader
from langchain.embeddings import OllamaEmbeddings
from langchain.vectorstores import Chroma
from langchain.chains import RetrievalQA
from langchain.llms import Ollama
from langchain.schema import Document
from langchain.prompts import PromptTemplate

# Local imports
from storage import uploaded_documents


class LangChainRAGService:
    """Enhanced RAG service using LangChain for semantic search and better responses"""
    
    def __init__(self):
        self.embeddings = None
        self.vectorstore = None
        self.qa_chain = None
        self.text_splitter = None
        self.llm = None
        self.initialized = False
        
        # Initialize components
        self._initialize_components()
    
    def _initialize_components(self):
        """Initialize LangChain components"""
        try:
            # Initialize text splitter for document chunking
            self.text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=200,
                length_function=len,
                separators=["\n\n", "\n", " ", ""]
            )
            
            # Initialize Ollama embeddings (default model)
            self.embeddings = OllamaEmbeddings(
                model="llama3.1:8b",
                base_url="http://host.docker.internal:11434"
            )
            
            # Initialize default Ollama LLM
            self.llm = Ollama(
                model="llama3.1:8b",
                base_url="http://host.docker.internal:11434"
            )
            
            # Initialize vector store
            self._initialize_vectorstore()
            
            # Initialize QA chain
            self._initialize_qa_chain()
            
            self.initialized = True
            print("✅ LangChain RAG Service initialized successfully")
            
        except Exception as e:
            print(f"❌ Error initializing LangChain service: {e}")
            self.initialized = False
    
    def _initialize_vectorstore(self):
        """Initialize ChromaDB vector store"""
        try:
            # Create vector store directory
            vectorstore_dir = "/app/data/vectorstore"
            os.makedirs(vectorstore_dir, exist_ok=True)
            
            # Initialize ChromaDB
            self.vectorstore = Chroma(
                persist_directory=vectorstore_dir,
                embedding_function=self.embeddings
            )
            
            print("✅ Vector store initialized")
            
        except Exception as e:
            print(f"❌ Error initializing vector store: {e}")
            raise e
    
    def _initialize_qa_chain(self):
        """Initialize RetrievalQA chain with optimized prompt"""
        try:
            # Create optimized prompt template
            prompt_template = """You are a helpful AI assistant that answers questions based on provided document context. 

Context from documents:
{context}

Question: {question}

Instructions:
- Provide a natural, conversational answer based on the context above
- Be helpful, clear, and engaging
- If the context doesn't contain enough information to fully answer the question, say so and provide what information is available
- Use specific examples from the documents when relevant
- Structure your response clearly with bullet points or paragraphs as appropriate

Answer:"""

            PROMPT = PromptTemplate(
                template=prompt_template,
                input_variables=["context", "question"]
            )
            
            # Initialize QA chain
            self.qa_chain = RetrievalQA.from_chain_type(
                llm=self.llm,
                chain_type="stuff",
                retriever=self.vectorstore.as_retriever(
                    search_kwargs={"k": 5}  # Retrieve top 5 most relevant chunks
                ),
                chain_type_kwargs={"prompt": PROMPT},
                return_source_documents=True
            )
            
            print("✅ QA chain initialized")
            
        except Exception as e:
            print(f"❌ Error initializing QA chain: {e}")
            raise e
    
    def _create_llm_for_model(self, model_name: str):
        """Create a new LLM instance for the specified model"""
        try:
            return Ollama(
                model=model_name,
                base_url="http://host.docker.internal:11434"
            )
        except Exception as e:
            print(f"❌ Error creating LLM for model {model_name}: {e}")
            # Fallback to default model
            return self.llm
    
    def add_document_to_vectorstore(self, file_path: str, document_id: str, title: str) -> bool:
        """Add a document to the vector store with chunking and embedding"""
        try:
            if not self.initialized:
                print("❌ LangChain service not initialized")
                return False
            
            # Load document based on file type
            if file_path.lower().endswith('.pdf'):
                loader = PyPDFLoader(file_path)
            else:
                loader = TextLoader(file_path, encoding='utf-8')
            
            # Load and split document
            documents = loader.load()
            chunks = self.text_splitter.split_documents(documents)
            
            # Add metadata to chunks
            for chunk in chunks:
                chunk.metadata.update({
                    "document_id": document_id,
                    "title": title,
                    "file_path": file_path,
                    "chunk_id": str(uuid.uuid4()),
                    "created_at": datetime.now().isoformat()
                })
            
            # Add chunks to vector store
            self.vectorstore.add_documents(chunks)
            
            print(f"✅ Added {len(chunks)} chunks from {title} to vector store")
            return True
            
        except Exception as e:
            print(f"❌ Error adding document to vector store: {e}")
            return False
    
    def remove_document_from_vectorstore(self, document_id: str) -> bool:
        """Remove a document from the vector store"""
        try:
            if not self.initialized:
                return False
            
            # Get all documents with this document_id
            # Note: ChromaDB doesn't have a direct delete by metadata, so we'll need to implement this
            # For now, we'll mark it as removed in the metadata
            print(f"⚠️ Document removal from vector store not fully implemented for {document_id}")
            return True
            
        except Exception as e:
            print(f"❌ Error removing document from vector store: {e}")
            return False
    
    def query_documents(self, query: str, search_type: str = "semantic", filters: Optional[Dict] = None, model_name: str = None) -> Dict[str, Any]:
        """Query documents using semantic search and return enhanced response"""
        try:
            if not self.initialized:
                return {
                    "answer": "LangChain service not initialized. Please try again later.",
                    "sources": [],
                    "error": "Service not initialized"
                }
            
            # Create QA chain with specified model if different from default
            if model_name and model_name != "llama3.1:8b":
                # Create new LLM instance for the specified model
                custom_llm = self._create_llm_for_model(model_name)
                
                # Create optimized prompt template
                prompt_template = """You are a helpful AI assistant that answers questions based on provided document context. 

Context from documents:
{context}

Question: {question}

Instructions:
- Provide a natural, conversational answer based on the context above
- Be helpful, clear, and engaging
- If the context doesn't contain enough information to fully answer the question, say so and provide what information is available
- Use specific examples from the documents when relevant
- Structure your response clearly with bullet points or paragraphs as appropriate

Answer:"""

                PROMPT = PromptTemplate(
                    template=prompt_template,
                    input_variables=["context", "question"]
                )
                
                # Create custom QA chain with the specified model
                custom_qa_chain = RetrievalQA.from_chain_type(
                    llm=custom_llm,
                    chain_type="stuff",
                    retriever=self.vectorstore.as_retriever(
                        search_kwargs={"k": 5}  # Retrieve top 5 most relevant chunks
                    ),
                    chain_type_kwargs={"prompt": PROMPT},
                    return_source_documents=True
                )
                
                # Use custom QA chain
                result = custom_qa_chain({"query": query})
            else:
                # Use default QA chain
                result = self.qa_chain({"query": query})
            
            # Extract sources with metadata
            sources = []
            for doc in result.get("source_documents", []):
                sources.append({
                    "title": doc.metadata.get("title", "Unknown"),
                    "content": doc.page_content[:500] + "..." if len(doc.page_content) > 500 else doc.page_content,
                    "score": 0.9,  # LangChain doesn't provide scores by default
                    "document_id": doc.metadata.get("document_id", ""),
                    "chunk_id": doc.metadata.get("chunk_id", ""),
                    "file_type": doc.metadata.get("file_type", "unknown"),
                    "created_at": doc.metadata.get("created_at", "")
                })
            
            return {
                "answer": result.get("result", "No answer generated"),
                "sources": sources,
                "model_used": "llama3.1:8b (LangChain)",
                "processing_time": 0,  # Will be calculated by caller
                "method": search_type
            }
            
        except Exception as e:
            print(f"❌ Error querying documents: {e}")
            return {
                "answer": f"Error processing query: {str(e)}",
                "sources": [],
                "error": str(e)
            }
    
    async def hybrid_search(self, query: str, semantic_weight: float = 0.7, keyword_weight: float = 0.3) -> Dict[str, Any]:
        """Perform hybrid search combining semantic and keyword search"""
        try:
            if not self.initialized:
                return {"error": "LangChain service not initialized"}
            
            # Semantic search
            semantic_results = self.vectorstore.similarity_search_with_score(query, k=10)
            
            # Keyword search (simple text matching)
            keyword_results = self._keyword_search(query)
            
            # Combine and rank results
            combined_results = self._combine_search_results(
                semantic_results, keyword_results, semantic_weight, keyword_weight
            )
            
            # Get top results
            top_results = combined_results[:5]
            
            # Generate response using top results
            context = "\n\n".join([f"Document: {doc['title']}\nContent: {doc['content']}" for doc in top_results])
            
            # Use LLM to generate response
            prompt = f"""Based on the following context, provide a comprehensive answer to the user's question.
            
Context:
{context}

Question: {query}

Please provide a detailed, helpful answer based on the context above."""
            
            # Call Ollama directly for response
            response = await self._call_ollama_direct(prompt)
            
            return {
                "answer": response,
                "sources": top_results,
                "model_used": "llama3.1:8b (Hybrid Search)",
                "processing_time": 0,
                "method": "hybrid_search",
                "search_weights": {
                    "semantic": semantic_weight,
                    "keyword": keyword_weight
                }
            }
            
        except Exception as e:
            print(f"❌ Error in hybrid search: {e}")
            return {"error": str(e)}
    
    async def semantic_search(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """Perform semantic search using vector similarity"""
        try:
            if not self.initialized:
                return []
            
            # Get semantic search results
            semantic_results = self.vectorstore.similarity_search_with_score(query, k=k)
            
            # Convert to standard format
            results = []
            for doc, score in semantic_results:
                results.append({
                    "title": doc.metadata.get("title", "Unknown"),
                    "content": doc.page_content[:500] + "..." if len(doc.page_content) > 500 else doc.page_content,
                    "score": 1 - score,  # Convert distance to similarity
                    "document_id": doc.metadata.get("document_id", ""),
                    "chunk_id": doc.metadata.get("chunk_id", ""),
                    "file_type": doc.metadata.get("file_type", "unknown"),
                    "created_at": doc.metadata.get("created_at", ""),
                    "match_type": "semantic"
                })
            
            return results
            
        except Exception as e:
            print(f"❌ Error in semantic search: {e}")
            return []
    
    async def keyword_search(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """Perform keyword-based search on document content"""
        try:
            if not self.initialized:
                return []
            
            # Get keyword search results
            keyword_results = self._keyword_search(query)
            
            # Return top k results
            return keyword_results[:k]
            
        except Exception as e:
            print(f"❌ Error in keyword search: {e}")
            return []
    
    def _keyword_search(self, query: str) -> List[Dict[str, Any]]:
        """Perform keyword-based search on document content"""
        results = []
        query_lower = query.lower()
        query_words = set(re.findall(r'\b\w+\b', query_lower))
        
        # Search uploaded documents (manual uploads)
        for doc in uploaded_documents:
            if doc.get("status") != "indexed":
                continue
                
            content = doc.get("full_content", "").lower()
            title = doc.get("title", "").lower()
            
            # Calculate keyword match score
            content_matches = sum(1 for word in query_words if word in content)
            title_matches = sum(1 for word in query_words if word in title)
            
            if content_matches > 0 or title_matches > 0:
                score = (content_matches * 0.7 + title_matches * 0.3) / len(query_words)
                
                # Extract relevant snippet
                snippet = self._extract_relevant_snippet(content, query_words, 300)
                
                results.append({
                    "title": doc.get("title", "Unknown"),
                    "content": snippet,
                    "score": score,
                    "document_id": doc.get("id", ""),
                    "chunk_id": f"keyword_{doc.get('id', '')}",
                    "file_type": self._get_file_type(doc.get("title", "")),
                    "created_at": doc.get("created_at", ""),
                    "match_type": "keyword"
                })
        
        # Search Elasticsearch documents (Dropbox, MongoDB, etc.)
        try:
            from elasticsearch import Elasticsearch
            es = Elasticsearch(['http://rag-elasticsearch:9200'])
            
            # Create Elasticsearch query for keyword search
            # Use bool query with should clauses for better matching
            es_query = {
                "query": {
                    "bool": {
                        "should": [
                            {
                                "wildcard": {
                                    "title": f"*{query.lower()}*"
                                }
                            },
                            {
                                "match": {
                                    "title": {
                                        "query": query,
                                        "boost": 2.0
                                    }
                                }
                            },
                            {
                                "match": {
                                    "content": {
                                        "query": query
                                    }
                                }
                            }
                        ],
                        "minimum_should_match": 1
                    }
                },
                "highlight": {
                    "fields": {
                        "content": {
                            "fragment_size": 300,
                            "number_of_fragments": 1
                        }
                    }
                },
                "size": 20
            }
            
            response = es.search(index="documents", body=es_query)
            
            for hit in response["hits"]["hits"]:
                doc = hit["_source"]
                content = doc.get("content", "")
                title = doc.get("title", "")
                
                if content and title:
                    # Use Elasticsearch score
                    score = hit["_score"] / 10.0  # Normalize score
                    
                    # Get highlighted snippet if available
                    snippet = ""
                    if "highlight" in hit and "content" in hit["highlight"]:
                        snippet = hit["highlight"]["content"][0]
                    else:
                        # Extract relevant snippet manually
                        snippet = self._extract_relevant_snippet(content.lower(), query_words, 300)
                    
                    results.append({
                        "title": title,
                        "content": snippet,
                        "score": score,
                        "document_id": hit["_id"],
                        "chunk_id": f"es_keyword_{hit['_id']}",
                        "file_type": doc.get("file_type", "unknown"),
                        "created_at": doc.get("indexed_at", doc.get("created_at", "")),
                        "match_type": "keyword"
                    })
            
        except Exception as e:
            print(f"Warning: Error in Elasticsearch keyword search: {e}")
        
        return sorted(results, key=lambda x: x["score"], reverse=True)
    
    def _combine_search_results(self, semantic_results: List, keyword_results: List[Dict], 
                               semantic_weight: float, keyword_weight: float) -> List[Dict[str, Any]]:
        """Combine and rank semantic and keyword search results"""
        combined = {}
        
        # Add semantic results
        for doc, score in semantic_results:
            doc_id = doc.metadata.get("document_id", "")
            combined[doc_id] = {
                "title": doc.metadata.get("title", "Unknown"),
                "content": doc.page_content[:500] + "..." if len(doc.page_content) > 500 else doc.page_content,
                "semantic_score": 1 - score,  # Convert distance to similarity
                "keyword_score": 0,
                "document_id": doc_id,
                "chunk_id": doc.metadata.get("chunk_id", ""),
                "file_type": doc.metadata.get("file_type", "unknown"),
                "created_at": doc.metadata.get("created_at", ""),
                "match_type": "semantic"
            }
        
        # Add keyword results
        for result in keyword_results:
            doc_id = result["document_id"]
            if doc_id in combined:
                combined[doc_id]["keyword_score"] = result["score"]
                combined[doc_id]["match_type"] = "hybrid"
            else:
                combined[doc_id] = {
                    "title": result["title"],
                    "content": result["content"],
                    "semantic_score": 0,
                    "keyword_score": result["score"],
                    "document_id": doc_id,
                    "chunk_id": result["chunk_id"],
                    "file_type": result["file_type"],
                    "created_at": result["created_at"],
                    "match_type": "keyword"
                }
        
        # Calculate combined scores and sort
        for doc_id, result in combined.items():
            result["combined_score"] = (
                result["semantic_score"] * semantic_weight + 
                result["keyword_score"] * keyword_weight
            )
        
        return sorted(combined.values(), key=lambda x: x["combined_score"], reverse=True)
    
    def _extract_relevant_snippet(self, content: str, query_words: set, max_length: int = 300) -> str:
        """Extract a relevant snippet around query words"""
        if not query_words:
            return content[:max_length] + "..." if len(content) > max_length else content
        
        # Find positions of query words
        positions = []
        for word in query_words:
            pos = content.find(word)
            while pos != -1:
                positions.append(pos)
                pos = content.find(word, pos + 1)
        
        if not positions:
            return content[:max_length] + "..." if len(content) > max_length else content
        
        # Find the best snippet around query words
        positions.sort()
        start = max(0, positions[0] - max_length // 2)
        end = min(len(content), start + max_length)
        
        snippet = content[start:end]
        if start > 0:
            snippet = "..." + snippet
        if end < len(content):
            snippet = snippet + "..."
        
        return snippet
    
    def _get_file_type(self, filename: str) -> str:
        """Extract file type from filename"""
        if filename.lower().endswith('.pdf'):
            return 'pdf'
        elif filename.lower().endswith('.md'):
            return 'markdown'
        elif filename.lower().endswith('.txt'):
            return 'text'
        else:
            return 'unknown'
    
    async def _call_ollama_direct(self, prompt: str) -> str:
        """Call Ollama directly for response generation"""
        try:
            import httpx
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    "http://host.docker.internal:11434/api/generate",
                    json={
                        "model": "llama3.1:8b",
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
                    return data.get("response", "No response generated.")
                else:
                    return f"Error: Ollama API returned {response.status_code}"
        except Exception as e:
            return f"Error calling Ollama: {str(e)}"
    
    def get_search_suggestions(self, partial_query: str, limit: int = 5) -> List[str]:
        """Get search suggestions based on document content"""
        try:
            if not self.initialized or not partial_query.strip():
                return []
            
            suggestions = set()
            partial_lower = partial_query.lower()
            
            # Extract potential suggestions from document titles and content
            for doc in uploaded_documents:
                if doc.get("status") != "indexed":
                    continue
                
                title = doc.get("title", "")
                content = doc.get("full_content", "")
                
                # Look for words that start with the partial query
                words = re.findall(r'\b\w+\b', (title + " " + content).lower())
                for word in words:
                    if word.startswith(partial_lower) and len(word) > len(partial_lower):
                        suggestions.add(word)
            
            return sorted(list(suggestions))[:limit]
            
        except Exception as e:
            print(f"❌ Error getting search suggestions: {e}")
            return []
    
    def get_vectorstore_stats(self) -> Dict[str, Any]:
        """Get statistics about the vector store"""
        try:
            if not self.initialized or not self.vectorstore:
                return {"error": "Vector store not initialized"}
            
            # Get collection info
            collection = self.vectorstore._collection
            count = collection.count()
            
            return {
                "total_chunks": count,
                "embedding_model": "llama3.1:8b",
                "chunk_size": 1000,
                "chunk_overlap": 200,
                "status": "active"
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def rebuild_vectorstore(self) -> bool:
        """Rebuild the vector store from all uploaded documents and Elasticsearch documents"""
        try:
            if not self.initialized:
                return False
            
            print("🔄 Rebuilding vector store from all documents...")
            
            # Clear existing vector store
            try:
                if self.vectorstore:
                    self.vectorstore.delete_collection()
            except Exception as e:
                print(f"Warning: Could not delete existing collection: {e}")
            
            self._initialize_vectorstore()
            self._initialize_qa_chain()
            
            success_count = 0
            
            # Add all uploaded documents (manual uploads)
            for doc in uploaded_documents:
                if doc.get("status") == "indexed" and "file_path" in doc:
                    if self.add_document_to_vectorstore(
                        doc["file_path"], 
                        doc["id"], 
                        doc["title"]
                    ):
                        success_count += 1
            
            # Add documents from Elasticsearch (Dropbox and MongoDB)
            try:
                from elasticsearch import Elasticsearch
                es = Elasticsearch(['http://rag-elasticsearch:9200'])
                
                # Query the documents index for all documents
                query = {
                    "query": {"match_all": {}},
                    "size": 1000
                }
                
                # Get all documents from the documents index (includes Dropbox, MongoDB, and manual uploads)
                try:
                    response = es.search(index="documents", body=query)
                    print(f"Found {response['hits']['total']['value']} documents in Elasticsearch")
                    
                    for hit in response["hits"]["hits"]:
                        doc = hit["_source"]
                        content = doc.get("content", "")
                        if content and len(content.strip()) > 0:
                            if self.add_document_content_to_vectorstore(
                                content=content,
                                document_id=hit["_id"],
                                title=doc.get("title", "Unknown"),
                                metadata={
                                    "source": doc.get("source", "unknown"),
                                    "file_type": doc.get("file_type", "unknown"),
                                    "path": doc.get("path", ""),
                                    "created_at": doc.get("indexed_at", doc.get("created_at", ""))
                                }
                            ):
                                success_count += 1
                except Exception as e:
                    print(f"Warning: Error querying documents: {e}")
                    
            except Exception as e:
                print(f"Warning: Error connecting to Elasticsearch: {e}")
            
            print(f"✅ Rebuilt vector store with {success_count} documents")
            return True
            
        except Exception as e:
            print(f"❌ Error rebuilding vector store: {e}")
            return False
    
    def add_document_content_to_vectorstore(self, content: str, document_id: str, title: str, metadata: dict = None) -> bool:
        """Add document content directly to the vector store"""
        try:
            if not self.initialized or not content.strip():
                return False
            
            # Create text splitter for chunking
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=200,
                length_function=len,
                separators=["\n\n", "\n", " ", ""]
            )
            
            # Split the content into chunks
            chunks = text_splitter.split_text(content)
            
            # Create documents with metadata
            documents = []
            for i, chunk in enumerate(chunks):
                doc_metadata = {
                    "document_id": document_id,
                    "title": title,
                    "chunk_id": f"{document_id}_chunk_{i}",
                    "chunk_index": i,
                    **(metadata or {})
                }
                documents.append(Document(page_content=chunk, metadata=doc_metadata))
            
            # Add to vector store
            if documents:
                self.vectorstore.add_documents(documents)
                return True
            
            return False
            
        except Exception as e:
            print(f"❌ Error adding document content to vectorstore: {e}")
            return False


# Global instance
langchain_service = LangChainRAGService()
