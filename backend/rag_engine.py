import os
import requests
import pandas as pd
from typing import List, Dict, Any, Union
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader, UnstructuredExcelLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_chroma import Chroma
from langchain.chains import RetrievalQA
from langchain_experimental.agents.agent_toolkits import create_pandas_dataframe_agent

# Load environment variables
load_dotenv()

# Configuration
PERSIST_DIRECTORY = os.path.join(os.path.dirname(__file__), "../chroma_db")
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200
# Ollama URL for Docker (accessing host)
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://host.docker.internal:11434")
OLLAMA_MODEL = "llama3"

class RAGEngine:
    def __init__(self):
        """Initialize the RAG Engine with Ollama Embeddings and ChromaDB."""
        print(f"Initializing RAG Engine...")
        print(f"Ollama URL: {OLLAMA_BASE_URL}")
        print(f"Ollama Model: {OLLAMA_MODEL}")
        
        # Check connection to Ollama
        self.check_ollama_connection()

        self.embeddings = OllamaEmbeddings(
            model=OLLAMA_MODEL,
            base_url=OLLAMA_BASE_URL
        )
        
        # Initialize ChromaDB
        self.vector_store = Chroma(
            persist_directory=PERSIST_DIRECTORY,
            embedding_function=self.embeddings
        )
        
        self.llm = ChatOllama(
            model=OLLAMA_MODEL,
            base_url=OLLAMA_BASE_URL,
            temperature=0
        )
        
        # Keep track of Excel files for Pandas Agent
        self.excel_files = []

    def check_ollama_connection(self):
        try:
            response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
            if response.status_code == 200:
                print("Successfully connected to Ollama!")
            else:
                print(f"WARNING: Connected to Ollama but got status {response.status_code}")
        except Exception as e:
            print(f"CRITICAL ERROR: Could not connect to Ollama at {OLLAMA_BASE_URL}. Error: {e}")

    def ingest_document(self, file_path: str) -> str:
        """
        Ingest a document (PDF, DOCX, XLSX), split it into chunks, and store embeddings.
        """
        print(f"Starting ingestion for {file_path}...")
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        file_ext = os.path.splitext(file_path)[1].lower()
        documents = []
        
        try:
            if file_ext == ".pdf":
                loader = PyPDFLoader(file_path)
                documents = loader.load()
            elif file_ext == ".docx":
                loader = Docx2txtLoader(file_path)
                documents = loader.load()
            elif file_ext == ".xlsx":
                # 1. For RAG: Load as text
                loader = UnstructuredExcelLoader(file_path, mode="elements")
                documents = loader.load()
                # 2. For Analysis: Keep path
                if file_path not in self.excel_files:
                    self.excel_files.append(file_path)
            else:
                return f"Unsupported file type: {file_ext}"
        except Exception as e:
            return f"Error loading file: {str(e)}"

        print(f"Loaded {len(documents)} document elements.")
        
        # Split text
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP
        )
        texts = text_splitter.split_documents(documents)
        print(f"Split into {len(texts)} chunks.")
        
        if not texts:
            return "No text found in document."

        # Store in Vector DB
        print("Generating embeddings and storing in ChromaDB...")
        self.vector_store.add_documents(texts)
        print("Ingestion complete.")
        
        return f"Successfully ingested {len(texts)} chunks from {os.path.basename(file_path)}"

    def ask(self, query: str) -> Dict[str, Any]:
        """
        Ask a question. Routes to Pandas Agent if it's a calculation on Excel, else RAG.
        """
        print(f"Processing query: {query}")
        
        # Simple heuristic to route to Pandas Agent
        # In a real app, use an LLM router
        is_calculation = any(keyword in query.lower() for keyword in ["ortalama", "toplam", "kaç tane", "average", "sum", "count", "analiz", "max", "min"])
        
        if is_calculation and self.excel_files:
            print("Routing to Pandas Agent...")
            try:
                # Create agent with all loaded excel files
                dfs = [pd.read_excel(f) for f in self.excel_files]
                # If multiple files, this might be complex, for now just use the last one or concat?
                # Let's use the last one for simplicity or the first one.
                # Better: Create agent for the most recent file
                df = dfs[-1] 
                
                agent = create_pandas_dataframe_agent(
                    self.llm,
                    df,
                    verbose=True,
                    allow_dangerous_code=True # Needed for experimental agent
                )
                
                response = agent.invoke(query)
                return {
                    "answer": response["output"],
                    "sources": [{"source": "Pandas Analysis", "page": "N/A", "content_snippet": "Calculated from Excel data"}]
                }
            except Exception as e:
                print(f"Pandas Agent failed: {e}. Falling back to RAG.")
                # Fallback to RAG if agent fails
        
        # Standard RAG
        print("Routing to RAG...")
        qa_chain = RetrievalQA.from_chain_type(
            llm=self.llm,
            chain_type="stuff",
            retriever=self.vector_store.as_retriever(),
            return_source_documents=True
        )
        
        result = qa_chain.invoke({"query": query})
        
        answer = result["result"]
        source_documents = result["source_documents"]
        
        sources = []
        for doc in source_documents:
            sources.append({
                "page": doc.metadata.get("page", "Unknown"),
                "source": os.path.basename(doc.metadata.get("source", "Unknown")),
                "content_snippet": doc.page_content[:100] + "..."
            })
            
        return {
            "answer": answer,
            "sources": sources
        }

# Global instance
rag_engine = RAGEngine()

if __name__ == "__main__":
    print("RAG Engine initialized.")
