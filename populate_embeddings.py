import os
import time
from google import genai
from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()

# Setup
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
driver = GraphDatabase.driver(
    os.getenv("NEO4J_URI"), 
    auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD"))
)
DB_NAME = os.getenv("NEO4J_DATABASE", "final")

def populate_person_embeddings():
    with driver.session(database=DB_NAME) as session:
        # CRITICAL FIX: We now MATCH the relationship to get Household data
        query = """
        MATCH (p:Person)-[:MEMBER_OF]->(h:Household)
        WHERE p.embedding IS NULL 
        RETURN 
            elementId(p) AS internal_id, 
            p.id AS person_id,
            p.age AS age,
            p.sex AS sex,
            p.employment_status AS emp_status,
            p.social_category AS social_cat,
            p.benefit_access_delay_days AS delay,
            h.state AS state,
            h.pin_code AS pin,
            h.monthly_income AS income,
            h.welfare_score AS welfare,
            h.urban_rural AS area
        LIMIT 500
        """
        # Note: Removed LIMIT or increased it for full run
        
        result = session.run(query)
        records = list(result)
        
        print(f"Found {len(records)} people to embed.")

        for record in records:
            # DATA FUSION: Combining Person stats with Household location/status
            text_to_embed = (
                f"Person {record['person_id']}: {record['age']} year old {record['sex']}, "
                f"living in {record['state']} (PIN: {record['pin']}, Area: {record['area']}). "
                f"Employment: {record['emp_status']}. Social Category: {record['social_cat']}. "
                f"Household Income: {record['income']}, Welfare Score: {record['welfare']}."
            )
            
            try:
                # API Call
                response = client.models.embed_content(
                    model="text-embedding-004",
                    contents=text_to_embed
                )
                vector = response.embeddings[0].values
                
                # Write back to the Person node
                session.run(
                    "MATCH (p:Person) WHERE elementId(p) = $id SET p.embedding = $vector",
                    {"id": record["internal_id"], "vector": vector}
                )
                print(f"✅ Embedded: {record['person_id']} ({record['state']})")
                
                # Sleep briefly to avoid hitting rate limits if using free tier
                time.sleep(0.5) 

            except Exception as e:
                print(f"❌ Error embedding {record['person_id']}: {e}")

if __name__ == "__main__":
    try:
        populate_person_embeddings()
    finally:
        driver.close()