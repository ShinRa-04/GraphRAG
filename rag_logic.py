import os
from dotenv import load_dotenv
from langchain_neo4j import Neo4jGraph, GraphCypherQAChain
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings

load_dotenv()

# 1. Connect to Neo4j
# LangChain's Neo4jGraph is a high-level wrapper that handles the driver for you
graph = Neo4jGraph(
    url=os.getenv("NEO4J_URI"),
    username=os.getenv("NEO4J_USER"),
    password=os.getenv("NEO4J_PASSWORD"),
    database=os.getenv("NEO4J_DATABASE", "final")
)

# 2. Setup Google AI (AI Studio / API Key only)
# No GCP Project ID required here
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    google_api_key=os.getenv("GEMINI_API_KEY"),
    temperature=0 # Keep it 0 for factual RAG
)

# 3. Initialize the GraphRAG Chain
# This chain: 
#   a) Looks at your graph schema 
#   b) Generates Cypher based on your question 
#   c) Runs the Cypher and answers the user
chain = GraphCypherQAChain.from_llm(
    llm=llm,
    graph=graph,
    verbose=True, # Set to True to see the generated Cypher in your console
    allow_dangerous_requests=True # Required in 2026 for Cypher generation
)

def get_graph_response(user_query: str):
    """Function to call from your test script"""
    try:
        # LangChain uses .invoke() for all chains
        result = chain.invoke({"query": user_query})
        return result["result"]
    except Exception as e:
        return f"LangChain Error: {str(e)}"

if __name__ == "__main__":
    # Test it directly
    print(get_graph_response("How many people live in Delhi?"))