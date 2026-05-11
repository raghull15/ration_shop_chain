import re
from db import cards_col

class Validator:
    @staticmethod
    def clear_cache():
        # No longer needed for Mongo but kept for compatibility
        pass

    @staticmethod
    def is_valid_ration_card(ration_card_no, family_head):
        # 1. Check Format
        if not re.match(r"^RC\d+$", ration_card_no):
            print(f"❌ REJECTED: Invalid format {ration_card_no}.")
            return False

        try:
            # 2. Check MongoDB for existence
            entry = cards_col.find_one({"ration_id": ration_card_no})
            if entry:
                stored_name = entry.get("head_name", "")
                return stored_name.lower() == family_head.lower()
        except Exception as e:
            print(f"[DB ERROR] Validation failed: {e}")

        print(f"❌ REJECTED: Card {ration_card_no} not found or name mismatch.")
        return False

    @staticmethod
    def is_chain_valid(chain):
        for i in range(1, len(chain)):
            current = chain[i]
            previous = chain[i - 1]
            if (
                current.hash != current.calculate_hash()
                or current.previous_hash != previous.hash
            ):
                return False
        return True

    @staticmethod
    def is_already_distributed(chain, ration_card_no, month):
        for block in chain:
            if isinstance(block.data, dict):
                if (
                    block.data.get("ration_card_no") == ration_card_no
                    and block.data.get("Distributed Month") == month
                ):
                    return True
        return False
