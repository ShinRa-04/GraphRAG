import os
from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()

URI = os.getenv("NEO4J_URI")
USER = os.getenv("NEO4J_USER")
PASSWORD = os.getenv("NEO4J_PASSWORD")

# The driver should be initialized once
driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))

def get_driver():
    return driver

def close_driver():
    driver.close()