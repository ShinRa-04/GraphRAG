import os
from rag_logic import get_graph_response
from dotenv import load_dotenv

load_dotenv()

# Example complex queries to test the hierarchy:
test_queries = [
    "Find me female residents in Maharashtra who have a high welfare score.",
    "Are there any elderly people in PIN code 110001 with low monthly income?",
    "List people in Jharkhand who have experienced long benefit access delays."
]

for query in test_queries:
    print(f"\n--- Testing Query: {query} ---")
    try:
        response = get_graph_response(query)
        print(f"Response: {response}")
    except Exception as e:
        print(f"Error: {e}")