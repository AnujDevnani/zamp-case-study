# Zamp Case Study - Invoice Processing (PS-1)

## Overview
This repository contains a fully automated, end-to-end invoice processing pipeline designed to handle vendor invoices, extract critical information, match them against a database of Purchase Orders (POs), and output a clear, reasoned decision (APPROVE, REJECT, or FLAG FOR REVIEW).

## Architecture
- **Orchestration**: `LangGraph` handles the 5-node processing pipeline (Ingest → Extract → Match → Validate → Decide).
- **Backend**: `FastAPI` providing REST endpoints and SSE streaming for live run updates.
- **Frontend**: `React + Vite + TailwindCSS` for a modern, real-time UI.
- **Persistence**: `SQLite` for run history and the PO dataset.
- **Observability**: `Loguru` for structured logging, `LangSmith` integration for tracing LLM executions.

## Getting Started

### Option 1: Docker (Recommended)
1. Copy `.env.example` to `.env` inside the `backend` folder and populate your `GOOGLE_API_KEY` and LangSmith variables.
2. Run `docker-compose up --build`.
3. Access the frontend at `http://localhost`.

### Option 2: Local Development
1. **Backend**:
   ```bash
   cd backend
   uv sync
   uv run generate_mock_data.py # Seeds the SQLite DB and generates test PDFs
   uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```
2. **Frontend**:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
3. Access the frontend at `http://localhost:5173`.

## Database Inspection
To easily view the mock Purchase Orders stored in the database, you can visit the following endpoint after starting the backend:
- `http://localhost:8000/pos` (returns the PO dataset in JSON format)

## Edge Cases Handled
- **Split POs**: A single PO billed across multiple invoices. Logic correctly identifies partial billing amounts.
- **Tolerance**: Invoices slightly exceeding PO amounts (e.g. shipping fees) are approved with caveats if they fall under the 5% / $100 tolerance threshold.
- **Scanned Documents**: Fallback to OCR (Tesseract/Vision) if the PDF does not contain extractable text layers.
- **LLM Failures / Garbled Data**: Graceful failure propagation that triggers a structured Review/Reject decision rather than crashing the pipeline.
