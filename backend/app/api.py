import asyncio
import uuid
import os
from fastapi import FastAPI, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse
from typing import Dict, Any
from loguru import logger
from dotenv import load_dotenv

load_dotenv()

from .schema import GraphState
from .graph import app_graph
from .db import init_history_db, save_run, get_run_history, get_all_pos

app = FastAPI(title="Zamp Case Study API")

# Setup CORS properly for production
cors_origins_str = os.environ.get("CORS_ALLOWED_ORIGINS", "*")
allowed_origins = [origin.strip() for origin in cors_origins_str.split(",")] if cors_origins_str != "*" else ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory store for active run streams (for demo purposes)
active_streams: Dict[str, asyncio.Queue] = {}
# In-memory store for completed run details (for demo purposes)
run_results: Dict[str, dict] = {}

UPLOAD_DIR = "mock_data/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.on_event("startup")
def on_startup():
    init_history_db()

def process_invoice_background(run_id: str, file_path: str, loop: asyncio.AbstractEventLoop):
    logger.info(f"Starting background processing for run {run_id} with file {file_path}")
    initial_state = GraphState(run_id=run_id, file_path=file_path)
    
    queue = active_streams.get(run_id)
    
    try:
        final_state_data = None
        for event in app_graph.stream(initial_state):
            if queue:
                node_name = list(event.keys())[0]
                state_data = event[node_name]
                final_state_data = state_data
                
                logger.debug(f"Run {run_id} completed node: {node_name}")
                
                snippet = f"Completed {node_name}"
                if node_name == "extract" and state_data.get("extracted_data"):
                    snippet = f"Extracted Vendor: {state_data.get('extracted_data').vendor_name}, Amount: {state_data.get('extracted_data').total_amount}"
                elif node_name == "match" and state_data.get("matched_po"):
                    snippet = f"Matched PO: {state_data.get('matched_po')}"
                elif node_name == "decide":
                    snippet = f"Decision: {state_data.get('final_decision')}"

                asyncio.run_coroutine_threadsafe(
                    queue.put({
                        "node": node_name,
                        "status": "completed",
                        "snippet": snippet
                    }),
                    loop
                )
                
        # Final State
        final_state = final_state_data or initial_state.dict()
        
        if hasattr(final_state, "get"):
            ext = final_state.get("extracted_data")
            vendor = ext.vendor_name if ext else "Unknown"
            amount = ext.total_amount if ext else 0.0
            decision = final_state.get("final_decision", "ERROR")
            reasoning = final_state.get("decision_reasoning", "")
            matched_po = final_state.get("matched_po")
        else:
            ext = getattr(final_state, "extracted_data", None)
            vendor = ext.vendor_name if ext else "Unknown"
            amount = ext.total_amount if ext else 0.0
            decision = getattr(final_state, "final_decision", "ERROR")
            reasoning = getattr(final_state, "decision_reasoning", "")
            matched_po = getattr(final_state, "matched_po", None)
        
        logger.info(f"Run {run_id} finished with decision: {decision}")
        
        save_run(run_id, os.path.basename(file_path), vendor, amount, decision, matched_po=matched_po)
        
        run_results[run_id] = {
            "decision": decision,
            "reasoning": reasoning,
            "vendor": vendor,
            "amount": amount,
            "matched_po": matched_po
        }
        
        if queue:
            asyncio.run_coroutine_threadsafe(
                queue.put({"node": "DONE"}),
                loop
            )
            
    except Exception as e:
        logger.error(f"Run {run_id} failed with error: {str(e)}")
        if queue:
            try:
                asyncio.run_coroutine_threadsafe(
                    queue.put({"node": "ERROR", "snippet": str(e)}),
                    loop
                )
            except Exception as inner_e:
                logger.error(f"Failed to put error in queue: {str(inner_e)}")
    finally:
        active_streams.pop(run_id, None)

@app.post("/runs")
async def start_run(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    run_id = str(uuid.uuid4())
    
    file_path = os.path.join(UPLOAD_DIR, f"{run_id}_{file.filename}")
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)
        
    active_streams[run_id] = asyncio.Queue()
    
    loop = asyncio.get_running_loop()
    background_tasks.add_task(process_invoice_background, run_id, file_path, loop)
    
    return {"run_id": run_id}

import json

@app.get("/runs/{run_id}/stream")
async def stream_run(run_id: str):
    queue = active_streams.get(run_id)
    if not queue:
        return {"error": "Run not found or already completed"}
        
    async def event_generator():
        while True:
            data = await queue.get()
            yield {"data": json.dumps(data)}
            if data.get("node") in ["DONE", "ERROR"]:
                break
                
    return EventSourceResponse(event_generator())

@app.get("/runs/{run_id}")
async def get_run_details(run_id: str):
    return run_results.get(run_id, {"status": "processing or not found"})

@app.get("/runs")
async def get_runs():
    return get_run_history()

@app.get("/pos")
async def get_pos():
    """Returns all purchase orders from the database so reviewers can inspect it."""
    return get_all_pos()
