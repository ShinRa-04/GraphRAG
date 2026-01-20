import os
import time
import concurrent.futures
from google import genai
from neo4j import GraphDatabase
from dotenv import load_dotenv
from tqdm import tqdm

load_dotenv()

# Config
BATCH_SIZE = 100  # Number of nodes to process in ONE api call
MAX_WORKERS = 5   # Number of parallel threads
DB_NAME = os.getenv("NEO4J_DATABASE", "final")

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
driver = GraphDatabase.driver(
    os.getenv("NEO4J_URI"), 
    auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD"))
)

def process_batch(batch_records):
    """Processes 100 nodes at once for maximum speed"""
    # 1. Prepare texts for Google
    texts = []
    for r in batch_records:
        text = (f"Person {r['person_id']}: {r['age']}yr {r['sex']}. "
                f"Loc: {r['state']}, {r['pin']}. Income: {r['income']}.")
        texts.append(text)

    try:
        # 2. Bulk Embed (Google allows up to 100 texts per call)
        response = client.models.embed_content(
            model="text-embedding-004",
            contents=texts
        )
        vectors = [e.values for e in response.embeddings]

        # 3. Bulk Update Neo4j (using UNWIND is MUCH faster)
        # We match internal IDs and set the vectors in one transaction
        data_to_update = []
        for i in range(len(batch_records)):
            data_to_update.append({
                "id": batch_records[i]["internal_id"],
                "vec": vectors[i]
            })

        with driver.session(database=DB_NAME) as session:
            session.run("""
                UNWIND $batch AS item
                MATCH (p:Person) WHERE elementId(p) = item.id
                SET p.embedding = item.vec
            """, {"batch": data_to_update})
            
        return len(batch_records)
    except Exception as e:
        if "429" in str(e):
            time.sleep(10)
        else:
            print(f"Batch Error: {e}")
        return 0

def run_fast_pipeline():
    with driver.session(database=DB_NAME) as session:
        print(f"🔍 Fetching nodes...")
        query = """
        MATCH (p:Person)-[:MEMBER_OF]->(h:Household)
        WHERE p.embedding IS NULL 
        RETURN 
            elementId(p) AS internal_id, p.id AS person_id,
            p.age AS age, p.sex AS sex, h.state AS state,
            h.pin_code AS pin, h.monthly_income AS income
        """
        results = list(session.run(query))
        total = len(results)
        
        # Split results into batches of 100
        batches = [results[i:i + BATCH_SIZE] for i in range(0, total, BATCH_SIZE)]

        print(f"🚀 Speeding up: Processing {len(batches)} batches of {BATCH_SIZE}...")
        
        with tqdm(total=total, desc="Total Nodes", unit="node") as pbar:
            with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
                futures = [executor.submit(process_batch, b) for b in batches]
                for future in concurrent.futures.as_completed(futures):
                    processed_count = future.result()
                    pbar.update(processed_count)

if __name__ == "__main__":
    run_fast_pipeline()
    driver.close()