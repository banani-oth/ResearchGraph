import os
from pymongo import MongoClient

# Connexion à MongoDB
client = MongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=3000)

# Base de données
db = client[os.environ.get("RESEARCHGRAPH_DB", "research_db")]

# Test de connexion
if __name__ == "__main__":
    client.admin.command("ping")
    print("Connexion MongoDB réussie !")
    print(db.list_collection_names())
