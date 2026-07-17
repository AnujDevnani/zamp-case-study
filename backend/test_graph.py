import os
from dotenv import load_dotenv
load_dotenv() # Load API keys

from app.schema import GraphState
from app.graph import app_graph
import uuid

def test_invoice(file_path: str):
    print(f"\n--- Testing {file_path} ---")
    if not os.path.exists(file_path):
        print("File not found!")
        return

    initial_state = GraphState(
        run_id=str(uuid.uuid4()),
        file_path=file_path
    )
    
    # Run the graph
    for event in app_graph.stream(initial_state):
        for k, v in event.items():
            print(f"Node completed: {k}")
            
    # Final state
    final_state = app_graph.invoke(initial_state)
    print("\n[Final Decision]")
    print(f"Decision: {final_state['final_decision']}")
    print(f"Reasoning: {final_state['decision_reasoning']}")
    print(f"Matched PO: {final_state.get('matched_po')}")
    print(f"Extracted Amount: {final_state['extracted_data'].total_amount if final_state['extracted_data'] else 'N/A'}")

if __name__ == "__main__":
    test_invoice("mock_data/inv_1_happy.pdf")
    test_invoice("mock_data/inv_2_split.pdf")
    test_invoice("mock_data/inv_3_tolerance.pdf")
    test_invoice("mock_data/inv_4_scanned.png")
