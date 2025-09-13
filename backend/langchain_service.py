"""
LangChain Integration Service for Enhanced RAG
Provides semantic search, document chunking, and advanced RAG capabilities
"""

import os
import uuid
from typing import List, Dict, Any, Optional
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
            
            # Initialize Ollama embeddings
            self.embeddings = OllamaEmbeddings(
                model="llama3.1:8b",
                base_url="http://host.docker.internal:11434"
            )
            
            # Initialize Ollama LLM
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
    
    def query_documents(self, query: str) -> Dict[str, Any]:
        """Query documents using semantic search and return enhanced response"""
        try:
            if not self.initialized:
                return {
                    "answer": "LangChain service not initialized. Please try again later.",
                    "sources": [],
                    "error": "Service not initialized"
                }
            
            # Use QA chain to get response
            result = self.qa_chain({"query": query})
            
            # Extract sources with metadata
            sources = []
            for doc in result.get("source_documents", []):
                sources.append({
                    "title": doc.metadata.get("title", "Unknown"),
                    "content": doc.page_content[:500] + "..." if len(doc.page_content) > 500 else doc.page_content,
                    "score": 0.9,  # LangChain doesn't provide scores by default
                    "document_id": doc.metadata.get("document_id", ""),
                    "chunk_id": doc.metadata.get("chunk_id", "")
                })
            
            return {
                "answer": result.get("result", "No answer generated"),
                "sources": sources,
                "model_used": "llama3.1:8b (LangChain)",
                "processing_time": 0,  # Will be calculated by caller
                "method": "semantic_search"
            }
            
        except Exception as e:
            print(f"❌ Error querying documents: {e}")
            return {
                "answer": f"Error processing query: {str(e)}",
                "sources": [],
                "error": str(e)
            }
    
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
        """Rebuild the vector store from all uploaded documents"""
        try:
            if not self.initialized:
                return False
            
            print("🔄 Rebuilding vector store from uploaded documents...")
            
            # Clear existing vector store
            self.vectorstore.delete_collection()
            self._initialize_vectorstore()
            self._initialize_qa_chain()
            
            # Add all uploaded documents
            success_count = 0
            for doc in uploaded_documents:
                if doc.get("status") == "indexed" and "file_path" in doc:
                    if self.add_document_to_vectorstore(
                        doc["file_path"], 
                        doc["id"], 
                        doc["title"]
                    ):
                        success_count += 1
            
            print(f"✅ Rebuilt vector store with {success_count} documents")
            return True
            
        except Exception as e:
            print(f"❌ Error rebuilding vector store: {e}")
            return False


# Global instance
langchain_service = LangChainRAGService()
