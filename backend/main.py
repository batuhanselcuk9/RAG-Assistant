import os
import shutil
from typing import List, Union
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
from rag_engine import rag_engine

app = FastAPI(title="RAG Assistant API", version="1.0")

# Pydantic Models
class QuestionRequest(BaseModel):
    question: str

class Source(BaseModel):
    page: Union[str, int] # Allow both string and integer
    source: str
    content_snippet: str

class AnswerResponse(BaseModel):
    answer: str
    sources: List[Source]

@app.post("/ingest")
async def ingest_document(file: UploadFile = File(...)):
    """
    Upload a document (PDF, DOCX, XLSX) to be ingested into the RAG system.
    """
    # Use a persistent directory for uploads so Pandas Agent can access them later
    upload_dir = "uploads"
    os.makedirs(upload_dir, exist_ok=True)
    
    file_path = os.path.join(upload_dir, file.filename)
    
    try:
        # Save uploaded file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Process the file
        result = rag_engine.ingest_document(file_path)
        return {"message": result}
    
    except Exception as e:
        # If error, maybe clean up? For now keep it for debugging
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ask", response_model=AnswerResponse)
async def ask_question(request: QuestionRequest):
    """
    Ask a question to the RAG system.
    """
    try:
        response = rag_engine.ask(request.question)
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
