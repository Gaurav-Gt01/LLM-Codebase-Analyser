import uvicorn
import os
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from contextlib import asynccontextmanager
import logging
import asyncio

# Import our services
from analysis_service import run_full_analysis, run_search_query
from joern_manager import wait_for_joern

# --- Logging ---
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- FastAPI App Lifecycle ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    # This code runs ON STARTUP
    logger.info("Application startup...")
    
    # --- THIS IS THE FIX ---
    # We remove the try/except block.
    # If wait_for_joern() fails, it will now raise an unhandled exception,
    # which will CRASH the container and stop Uvicorn from starting.
    # This is the correct behavior.
    await wait_for_joern()
    
    yield
    
    # This code runs ON SHUTDOWN
    logger.info("Application shutdown...")

# --- App Initialization ---
app = FastAPI(lifespan=lifespan)

# --- CORS Configuration ---
origins = [
    "http://localhost:8081",
    "http://127.0.0.1:8081",
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Models ---
class SearchQuery(BaseModel):
    query: str

class AnalysisResult(BaseModel):
    dfd_mermaid: str
    uid_mermaid: str
    metadata: dict

class SearchResult(BaseModel):
    results: str

# --- Endpoints ---
@app.post("/analyze", response_model=AnalysisResult)
async def analyze_codebase(zip_file: UploadFile = File(...)):
    """
    Endpoint to upload a .zip file, save it, and run a full analysis.
    """
    # Create a temporary path to save the uploaded file
    upload_dir = "/app/uploads"
    os.makedirs(upload_dir, exist_ok=True)
    temp_zip_path = os.path.join(upload_dir, zip_file.filename)
    
    # Save the uploaded file
    try:
        # Saving a file is I/O bound, run it in a thread
        await asyncio.to_thread(shutil.copyfileobj, zip_file.file, open(temp_zip_path, "wb"))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")
    finally:
        zip_file.file.close()

    # Run the analysis using the saved file
    try:
        analysis_data = await run_full_analysis(temp_zip_path)
        return analysis_data
    except Exception as e:
        # Catch-all for any analysis failures
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/search", response_model=SearchResult)
async def search_codebase(query: SearchQuery):
    """
    Endpoint to run a specific search query against the (already analyzed) codebase.
    """
    try:
        search_results = await run_search_query(query.query)
        return {"results": search_results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
def read_root():
    return {"message": "LLM Code Analyser Backend is running."}

# --- Main entry point for uvicorn ---
if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

