import json
import os
import time
from block import Block


class Blockchain:
    STORAGE_FILE = "blockchain.json"

    def __init__(self):
        if not os.path.exists(Blockchain.STORAGE_FILE):
            self.chain = [self.create_genesis_block()]
            self.save_chain()
        else:
            self.chain = self.load_chain()
        print(
            f"[SYSTEM] Blockchain Active. Storage: {os.path.abspath(Blockchain.STORAGE_FILE)}"
        )

    def reload(self):
        self.chain = self.load_chain()

    def load_chain(self):
        if os.path.exists(Blockchain.STORAGE_FILE):
            try:
                with open(Blockchain.STORAGE_FILE, "r") as f:
                    chain_data = json.load(f)
                    recovered_chain = []
                    for b in chain_data:
                        block = Block(
                            b["index"], b["timestamp"], b["data"], b["previous_hash"]
                        )
                        block.hash = b["hash"]
                        recovered_chain.append(block)
                    return recovered_chain
            except Exception:
                pass
        return [self.create_genesis_block()]

    def save_chain(self):
        chain_to_save = []
        for b in self.chain:
            chain_to_save.append(
                {
                    "index": b.index,
                    "timestamp": b.timestamp,
                    "data": b.data,
                    "previous_hash": b.previous_hash,
                    "hash": b.hash,
                }
            )
        with open(Blockchain.STORAGE_FILE, "w") as f:
            json.dump(chain_to_save, f, indent=4)

    def create_genesis_block(self):
        return Block(0, time.time(), "Ration System Genesis Block", "0")

    def add_block(self, data):
        new_block = Block(len(self.chain), time.time(), data, self.chain[-1].hash)
        self.chain.append(new_block)
        self.save_chain()

    def display_chain(self):
        for block in self.chain:
            print(f"Index: {block.index}")
            print(f"Data: {block.data}")
            print(f"Hash: {block.hash}")
            print(f"Previous Hash: {block.previous_hash}")
            print("-" * 30)
