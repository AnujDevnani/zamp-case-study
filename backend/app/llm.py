import os
from langchain_google_genai import ChatGoogleGenerativeAI

def get_llm():
    # Attempt to get API key from environment
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        print("WARNING: GOOGLE_API_KEY not set. Using dummy key. LLM calls will fail.")
        os.environ["GOOGLE_API_KEY"] = "dummy"
        
    return ChatGoogleGenerativeAI(
        model="gemini-3.1-flash-lite",
        temperature=0.0
    )
