"""
One-time script to backfill existing ration cards onto the blockchain.
Run this ONCE, then delete this file.
"""

from dotenv import load_dotenv

load_dotenv()

from blockchain import Blockchain  # noqa: E402
from db import cards_col, blockchain_col  # noqa: E402

blockchain = Blockchain()

# Get all cards from MongoDB
all_cards = list(cards_col.find({}, {"_id": 0}))

# Get all card IDs already recorded on the blockchain
recorded_ids = set()
for block_doc in blockchain_col.find({}):
    data = block_doc.get("data", {})
    if isinstance(data, dict) and data.get("type") == "CARD_ISSUANCE":
        recorded_ids.add(data.get("ration_id"))

# Backfill missing cards
count = 0
for card in all_cards:
    rid = card.get("ration_id")
    if rid not in recorded_ids:
        block_data = {
            "type": "CARD_ISSUANCE",
            "ration_id": rid,
            "holder_name": card.get("head_name", "Unknown"),
        }
        blockchain.add_block(block_data)
        print(f"[OK] Added block for {rid} ({card.get('head_name')})")
        count += 1

if count == 0:
    print("All cards are already on the blockchain!")
else:
    print(f"\nDone! Added {count} blocks. Total blocks: {len(blockchain.chain)}")
