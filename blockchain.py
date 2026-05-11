import time
from block import Block
from db import blockchain_col

class Blockchain:
    def __init__(self):
        self.chain = self.load_chain()
        if not self.chain:
            print("[SYSTEM] Creating Genesis Block in MongoDB...")
            self.create_genesis_block()
            self.chain = self.load_chain()
        print(f"[SYSTEM] Blockchain Active. Blocks: {len(self.chain)}")

    def reload(self):
        self.chain = self.load_chain()

    def load_chain(self):
        try:
            # Load all blocks from MongoDB sorted by index
            blocks_data = blockchain_col.find().sort("index", 1)
            recovered_chain = []
            for b in blocks_data:
                block = Block(
                    b["index"], b["timestamp"], b["data"], b["previous_hash"]
                )
                block.hash = b["hash"]
                recovered_chain.append(block)
            return recovered_chain
        except Exception as e:
            print(f"[ERROR] Could not load blockchain from MongoDB: {e}")
            return []

    def create_genesis_block(self):
        genesis_block = Block(0, time.time(), "Ration System Genesis Block", "0")
        self.save_block(genesis_block)
        return genesis_block

    def save_block(self, b):
        # Save a single block to MongoDB (Append-Only)
        # Create a readable summary for Compass
        if isinstance(b.data, str):
            desc = b.data
        elif isinstance(b.data, dict):
            btype = b.data.get("type", "")
            if btype == "CARD_ISSUANCE":
                desc = f"Card Issued: {b.data.get('ration_id')} to {b.data.get('holder_name')}"
            elif "Items Distributed" in b.data:
                desc = f"Distribution: {b.data.get('ration_card_no')} - {b.data.get('Distributed Month', '')}"
            else:
                desc = str(b.data)
        else:
            desc = str(b.data)

        block_data = {
            "index": b.index,
            "timestamp": b.timestamp,
            "description": desc,
            "data": b.data,
            "previous_hash": b.previous_hash,
            "hash": b.hash
        }
        blockchain_col.insert_one(block_data)

    def add_block(self, data):
        new_block = Block(len(self.chain), time.time(), data, self.chain[-1].hash)
        self.chain.append(new_block)
        self.save_block(new_block)

    def display_chain(self):
        for block in self.chain:
            print(f"Index: {block.index}")
            print(f"Data: {block.data}")
            print(f"Hash: {block.hash}")
            print(f"Previous Hash: {block.previous_hash}")
            print("-" * 30)
