# RAG Assistant

A "Senior" level Retrieval-Augmented Generation (RAG) system built with a microservices architecture.

## Architecture

- **Frontend**: Streamlit (UI for file upload and chat)
- **Backend**: FastAPI (Async API for ingestion and retrieval)
- **AI Engine**: LangChain + Ollama
- **Database**: ChromaDB (Vector Store for embeddings)

## Features

- **PDF Ingestion**: Upload PDF files, split into chunks, and store embeddings.
- **Context-Aware Q&A**: Ask questions about the uploaded documents.
- **Source Citation**: Answers include page numbers and source filenames.
- **Dockerized**: Easy deployment with Docker Compose.

## Setup & Run

1.  **Install Ollama**
    - Download and install from [ollama.com](https://ollama.com).
    - Run `ollama pull llama3` in your terminal.

2.  **Run with Docker Compose**
    ```bash
    docker-compose up --build
    ```

3.  **Access the App**
    - Frontend: [http://localhost:8501](http://localhost:8501)
    - Backend Docs: [http://localhost:8000/docs](http://localhost:8000/docs)

## Development

- **Backend**: Located in `backend/`. Run locally with `uvicorn backend.main:app --reload`.
- **Frontend**: Located in `frontend/`. Run locally with `streamlit run frontend/app.py`.
