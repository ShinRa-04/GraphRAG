import uuid
from fastapi import FastAPI, BackgroundTasks, HTTPException
from pydantic import BaseModel
from rag_logic import get_graph_response

app = FastAPI()

# 1. Temporary storage for RAG results
# In a real app, use Redis or a Database
results_storage = {}

class QueryRequest(BaseModel):
    question: str

# --- ENDPOINT 1: TAKE THE QUESTION ---
@app.post("/submit_question")
async def submit_question(request: QueryRequest, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())
    
    # Store initial state
    results_storage[job_id] = {"status": "processing", "answer": None}
    
    # Run the heavy RAG logic in the background
    background_tasks.add_task(run_rag_task, job_id, request.question)
    
    return {"job_id": job_id, "message": "Question received. Processing in background."}

# --- ENDPOINT 2: DISPLAY THE OUTPUT ---
@app.get("/rag_result/{job_id}")
async def get_rag_result(job_id: str):
    if job_id not in results_storage:
        raise HTTPException(status_code=404, detail="Job ID not found")
    
    return results_storage[job_id]

# --- BACKGROUND HELPER ---
def run_rag_task(job_id: str, question: str):
    try:
        # This calls your LangChain logic
        answer = get_graph_response(question)
        results_storage[job_id] = {"status": "completed", "answer": answer}
    except Exception as e:
        results_storage[job_id] = {"status": "error", "answer": str(e)}