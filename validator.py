import json
import os


class Validator:
    STORAGE_FILE = "ration_cards.json"
    DEFAULT_CARDS = {"1234567890": "john", "9876543210": "cena"}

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
    def is_valid_ration_card(ration_card_no, family_head):
        if Validator.VALID_RATION_CARDS is None:
            if not os.path.exists(Validator.STORAGE_FILE):
                Validator.VALID_RATION_CARDS = Validator.DEFAULT_CARDS.copy()
                Validator.save_cards(Validator.VALID_RATION_CARDS)
            else:
                Validator.VALID_RATION_CARDS = Validator.load_cards()
            print(
                f"✅ [SYSTEM] Card Database Active. Storage: {os.path.abspath(Validator.STORAGE_FILE)}"
            )

        if ration_card_no in Validator.VALID_RATION_CARDS:
            return (
                Validator.VALID_RATION_CARDS[ration_card_no].lower()
                == family_head.lower()
            )
        else:
            Validator.VALID_RATION_CARDS[ration_card_no] = family_head
            Validator.save_cards(Validator.VALID_RATION_CARDS)
            print(
                f"🆕 [INFO] Permanent Registration: Card {ration_card_no} -> {family_head}."
            )
            return True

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
