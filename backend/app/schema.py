from typing import List, Optional
from pydantic import BaseModel, Field

class LineItem(BaseModel):
    description: str = Field(description="Description of the item")
    amount: float = Field(description="Total amount for this line item")

class InvoiceExtraction(BaseModel):
    vendor_name: Optional[str] = Field(default=None, description="Name of the vendor")
    date: Optional[str] = Field(default=None, description="Date of the invoice (YYYY-MM-DD)")
    invoice_number: Optional[str] = Field(default=None, description="Invoice number or ID")
    po_reference: Optional[str] = Field(default=None, description="Purchase order reference (e.g. PO-1001)")
    line_items: List[LineItem] = Field(default_factory=list, description="List of items on the invoice")
    total_amount: Optional[float] = Field(default=None, description="Total amount of the invoice")
    confidence: float = Field(default=1.0, description="Overall confidence score for extraction (0.0 to 1.0)")

class MatchCandidate(BaseModel):
    po_number: str
    vendor_name: str
    total_amount: float
    status: str
    match_score: float = Field(description="Score from 0-100 indicating confidence of match")
    reasoning: str

class ValidationResult(BaseModel):
    is_valid: bool
    reasons: List[str] = Field(default_factory=list)

class GraphState(BaseModel):
    run_id: str
    file_path: str
    is_scanned: bool = False
    raw_text: str = ""
    
    extracted_data: Optional[InvoiceExtraction] = None
    
    match_candidates: List[MatchCandidate] = Field(default_factory=list)
    matched_po: Optional[str] = None
    
    validation: Optional[ValidationResult] = None
    
    final_decision: str = "" # APPROVE, REJECT, FLAG_FOR_REVIEW
    decision_reasoning: str = ""
