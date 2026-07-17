import os
from pypdf import PdfReader
from PIL import Image
import pytesseract
from rapidfuzz import process, fuzz
from .schema import GraphState, InvoiceExtraction, MatchCandidate, ValidationResult
from .llm import get_llm
from .db import get_all_pos, get_invoiced_amount_for_po
from langchain_core.prompts import ChatPromptTemplate

def ingest_node(state: GraphState) -> GraphState:
    file_path = state.file_path
    raw_text = ""
    is_scanned = False
    
    if file_path.lower().endswith(".pdf"):
        try:
            reader = PdfReader(file_path)
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    raw_text += text + "\n"
            if len(raw_text.strip()) < 50:
                is_scanned = True
        except Exception as e:
            is_scanned = True

    if file_path.lower().endswith((".png", ".jpg", ".jpeg")) or is_scanned:
        # Fallback to OCR
        # Need to install tesseract locally for this to work perfectly, or we mock it for demo if it fails
        try:
            is_scanned = True
            if file_path.lower().endswith(".pdf"):
                # Real implementation: convert PDF page to image using pymupdf
                import fitz
                doc = fitz.open(file_path)
                ocr_text = ""
                for page in doc:
                    pix = page.get_pixmap(dpi=150)
                    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                    ocr_text += pytesseract.image_to_string(img) + "\n"
                raw_text = ocr_text
            else:
                img = Image.open(file_path)
                raw_text = pytesseract.image_to_string(img)
        except Exception as e:
            raw_text = f"OCR Failed: {str(e)}. "
            
    state.raw_text = raw_text
    state.is_scanned = is_scanned
    return state

def extract_node(state: GraphState) -> GraphState:
    llm = get_llm()
    structured_llm = llm.with_structured_output(InvoiceExtraction)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an expert data extraction algorithm. Extract the requested fields from the invoice text. If a field is missing, leave it null. For confidence, estimate a score from 0.0 to 1.0 based on how clear the text is. If the text seems like garbled OCR output, lower the confidence."),
        ("human", "Invoice Text:\n{text}")
    ])
    
    chain = prompt | structured_llm
    
    try:
        extraction = chain.invoke({"text": state.raw_text})
        state.extracted_data = extraction
    except Exception as e:
        # Fallback if LLM fails
        state.extracted_data = InvoiceExtraction(
            vendor_name="UNKNOWN",
            total_amount=0.0,
            confidence=0.0,
            line_items=[]
        )
    return state

def match_node(state: GraphState) -> GraphState:
    extraction = state.extracted_data
    pos = get_all_pos()
    
    candidates = []
    
    if not extraction or not extraction.vendor_name:
        state.match_candidates = []
        return state
        
    # FIRST: Exact PO match if po_reference is provided
    if extraction.po_reference:
        for po in pos:
            if po["po_number"].lower() == extraction.po_reference.lower():
                reasoning = f"Matched exact PO reference '{extraction.po_reference}'."
                candidates.append(MatchCandidate(
                    po_number=po["po_number"],
                    vendor_name=po["vendor_name"],
                    total_amount=po["total_amount"],
                    status=po["status"],
                    match_score=100.0,
                    reasoning=reasoning
                ))
                state.match_candidates = candidates
                state.matched_po = po["po_number"]
                return state
                
    vendor_names = [po["vendor_name"] for po in pos]
    
    # Fuzzy match vendor name
    matches = process.extract(extraction.vendor_name, vendor_names, scorer=fuzz.token_sort_ratio, limit=3)
    
    for match_tuple in matches:
        matched_name, score, index = match_tuple
        if score > 60:
            po = pos[index]
            reasoning = f"Matched vendor '{matched_name}' with score {score}."
            candidates.append(MatchCandidate(
                po_number=po["po_number"],
                vendor_name=po["vendor_name"],
                total_amount=po["total_amount"],
                status=po["status"],
                match_score=score,
                reasoning=reasoning
            ))
            
    state.match_candidates = candidates
    if candidates:
        state.matched_po = candidates[0].po_number
    return state

def validate_node(state: GraphState) -> GraphState:
    extraction = state.extracted_data
    candidates = state.match_candidates
    
    reasons = []
    is_valid = True
    
    if not extraction or extraction.total_amount is None:
        is_valid = False
        reasons.append("Missing total amount on invoice.")
        state.validation = ValidationResult(is_valid=is_valid, reasons=reasons)
        return state
        
    if not candidates:
        is_valid = False
        reasons.append(f"No matching PO found for vendor '{extraction.vendor_name}'.")
        state.validation = ValidationResult(is_valid=is_valid, reasons=reasons)
        return state
        
    best_match = candidates[0]
    
    invoice_amount = extraction.total_amount
    po_amount = best_match.total_amount
    invoiced_so_far = get_invoiced_amount_for_po(best_match.po_number)
    available_amount = po_amount - invoiced_so_far
    
    # Business Rules
    # 1. Exact match
    if invoice_amount == available_amount:
        reasons.append(f"Amount matches available PO balance exactly (${invoice_amount}).")
    # 2. Split PO (Invoice is less than available balance)
    elif invoice_amount < available_amount:
        reasons.append(f"Invoice amount (${invoice_amount}) is less than available PO balance (${available_amount}). Assuming split/partial invoice.")
    # 3. Tolerance check
    else:
        diff = invoice_amount - available_amount
        if diff <= (po_amount * 0.05) or diff <= 100:
            reasons.append(f"Invoice amount (${invoice_amount}) exceeds available PO balance (${available_amount}) but is within 5% / $100 tolerance of total PO.")
        else:
            is_valid = False
            reasons.append(f"Invoice amount (${invoice_amount}) exceeds available PO balance (${available_amount}) beyond allowable tolerance.")
            
    if extraction.confidence < 0.7:
        is_valid = False
        reasons.append("Low confidence in data extraction (possibly poor OCR).")
        
    state.validation = ValidationResult(is_valid=is_valid, reasons=reasons)
    return state

def decide_node(state: GraphState) -> GraphState:
    val = state.validation
    
    if not val:
        state.final_decision = "REJECT"
        state.decision_reasoning = "System error during validation."
        return state
        
    if val.is_valid:
        state.final_decision = "APPROVE"
        state.decision_reasoning = " | ".join(val.reasons)
    else:
        # Determine if reject or flag without string matching
        extraction = state.extracted_data
        candidates = state.match_candidates
        
        is_hard_reject = False
        
        # Tolerance exceeded is a hard reject
        if candidates and extraction and extraction.total_amount is not None:
            best_match = candidates[0]
            po_amount = best_match.total_amount
            invoiced_so_far = get_invoiced_amount_for_po(best_match.po_number)
            available_amount = po_amount - invoiced_so_far
            diff = extraction.total_amount - available_amount
            if extraction.total_amount > available_amount and diff > (po_amount * 0.05) and diff > 100:
                is_hard_reject = True
                
        # If no PO matched, flag for review instead of reject
        if not candidates:
            is_hard_reject = False 
            
        # Low confidence -> flag
        if extraction and extraction.confidence < 0.7:
            is_hard_reject = False
            
        if is_hard_reject:
            state.final_decision = "REJECT"
        else:
            state.final_decision = "FLAG_FOR_REVIEW"
            
        state.decision_reasoning = " | ".join(val.reasons)
        
    return state
