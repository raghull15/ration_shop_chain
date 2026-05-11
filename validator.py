import json
import os
import re


class Validator:
    STORAGE_FILE = "ration_cards.json"
    DEFAULT_CARDS = {"RC101": "john", "RC102": "cena"}

    @staticmethod
    def load_cards():
        if os.path.exists(Validator.STORAGE_FILE):
            with open(Validator.STORAGE_FILE, "r") as f:
                return json.load(f)
        return Validator.DEFAULT_CARDS.copy()

    @staticmethod
    def save_cards(cards):
        with open(Validator.STORAGE_FILE, "w") as f:
            json.dump(cards, f, indent=4)

    VALID_RATION_CARDS = None

    @staticmethod
    def clear_cache():
        Validator.VALID_RATION_CARDS = None

    @staticmethod
    def is_valid_ration_card(ration_card_no, family_head):

        # 1. Check Format (Must be RC followed by 3 digits)
        if not re.match(r"^RC\d{3}$", ration_card_no):
            print(f"❌ REJECTED: Invalid format {ration_card_no}. Must be RC###.")
            return False

        if Validator.VALID_RATION_CARDS is None:
            if not os.path.exists(Validator.STORAGE_FILE):
                Validator.VALID_RATION_CARDS = Validator.DEFAULT_CARDS.copy()
                Validator.save_cards(Validator.VALID_RATION_CARDS)
            else:
                Validator.VALID_RATION_CARDS = Validator.load_cards()

        # 2. Strict Check: Card MUST already exist in the database
        if ration_card_no in Validator.VALID_RATION_CARDS:
            entry = Validator.VALID_RATION_CARDS[ration_card_no]
            # Support both old string format and new dict format
            if isinstance(entry, dict):
                stored_name = entry.get("head_name", "")
            else:
                stored_name = entry
            return stored_name.lower() == family_head.lower()

        # If card is not found, return False (instead of registering it)
        print(f"❌ REJECTED: Card {ration_card_no} not found in registered database.")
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
