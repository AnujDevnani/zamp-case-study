# Business Logic Assumptions

During the implementation of the invoice processing pipeline, several core assumptions and thresholds were established to guide the decision-making engine. These guardrails ensure that the system handles edge cases gracefully, balancing automation with necessary human oversight.

## 1. Tolerance Rule (5% / $100)
**Assumption:** Invoices frequently have slight discrepancies from the original Purchase Order (PO) due to shipping costs, minor taxes, or currency fluctuations. 
**Implementation:** If an invoice amount exceeds the available PO balance, it is not immediately rejected unless the difference is greater than **5% of the total PO amount** AND strictly greater than **$100**. Any overage within this tolerance is flagged for human review or approved (depending on strictness settings), but an overage exceeding this threshold results in a hard `REJECT`.

## 2. Vendor Fuzzy-Matching Threshold (60)
**Assumption:** OCR extraction of vendor names is imperfect and corporate names often vary between POs and invoices (e.g., "Acme Corp" vs "Acme Corporation LLC").
**Implementation:** When an exact PO reference is absent, the system falls back to a fuzzy string match between the extracted vendor name and the vendor names in the PO database. We utilize a `token_sort_ratio` with a minimum acceptance threshold of **60/100**. Scores below 60 are considered "No Match" and the invoice is flagged for review.

## 3. Prioritizing Exact PO References
**Assumption:** Explicit references are inherently more reliable than probabilistic text matching.
**Implementation:** If the LLM successfully extracts a PO number directly from the invoice text, the system will *always* attempt an exact lookup first. Only if the exact PO reference is missing or invalid will the pipeline fall back to the fuzzy vendor-name match.

## 4. Cumulative PO Tracking (Split-POs)
**Assumption:** A single PO may cover multiple partial deliveries (split invoices). We must ensure that vendors do not exceed the total PO amount across multiple distinct invoices.
**Implementation:** The system dynamically calculates the `available_amount` by summing the amounts of all previously `APPROVE`d runs against that PO. 
*Note:* Invoices that result in a `FLAG_FOR_REVIEW` or `REJECT` are strictly **excluded** from this cumulative sum. This prevents a pending or fraudulent invoice from locking up the PO balance. If a flagged invoice is later manually approved, it will be included in the sum for all future evaluations.

## 5. Nuanced Routing: FLAG vs. REJECT
**Assumption:** Hard rejections should be reserved for definitive business rule violations, whereas data extraction anomalies require human context.
**Implementation:** 
* **FLAG_FOR_REVIEW:** Assigned when the system lacks the confidence or context to proceed (e.g., LLM confidence score < 0.7, missing total amount, or no matching PO found). This ensures that a legitimate invoice isn't instantly binned due to a typo or poor scan quality.
* **REJECT:** Strictly reserved for irresolvable business violations (e.g., exceeding the PO limit beyond the established tolerance).
