import os
import ssl
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.environ.get("MONGO_URI")

if not MONGO_URI:
    print(
        "\n[WARNING] MONGO_URI not found in environment. Using local mode (this will not work on Render)."
    )
    client = MongoClient("mongodb://localhost:27017/")
else:
    # Build a custom SSL context that works on all platforms
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    client = MongoClient(
        MONGO_URI,
        tls=True,
        tlsAllowInvalidCertificates=True,
        tlsAllowInvalidHostnames=True,
        serverSelectionTimeoutMS=10000,
        connectTimeoutMS=10000,
        retryWrites=True,
    )

    # Debug: print masked URI
    masked = MONGO_URI[:30] + "..." if len(MONGO_URI) > 30 else MONGO_URI
    print(f"[SYSTEM] Connecting to: {masked}")

db = client["ration_chain_db"]

# Collections
blockchain_col = db["blockchain"]
applications_col = db["applications"]
cards_col = db["ration_cards"]
config_col = db["config"]

print(f"[SYSTEM] Connected to MongoDB: {db.name}")
