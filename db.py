import os
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.environ.get("MONGO_URI")

if not MONGO_URI:
    print(
        "\n[WARNING] MONGO_URI not found in environment. Using local mode (this will not work on Render)."
    )
    # For local development if Atlas isn't ready
    client = MongoClient("mongodb://localhost:27017/")
else:
    import certifi
    try:
        # Try with proper certificates first
        client = MongoClient(
            MONGO_URI, 
            tlsCAFile=certifi.where(),
            serverSelectionTimeoutMS=5000,
            retryWrites=True
        )
        # Test the connection
        client.admin.command('ping')
        print("[SYSTEM] Connected with SSL certificates")
    except Exception:
        # Fallback: skip certificate verification (works on Render free tier)
        client = MongoClient(
            MONGO_URI,
            tls=True,
            tlsAllowInvalidCertificates=True,
            serverSelectionTimeoutMS=5000,
            retryWrites=True
        )
        print("[SYSTEM] Connected with relaxed SSL")

db = client["ration_chain_db"]

# Collections
blockchain_col = db["blockchain"]
applications_col = db["applications"]
cards_col = db["ration_cards"]
config_col = db["config"]

print(f"[SYSTEM] Connected to MongoDB: {db.name}")
