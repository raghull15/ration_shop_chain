from blockchain import Blockchain
from ration_manager import RationManager
from validator import Validator
from datetime import datetime

blockchain = Blockchain()
ration_manager = RationManager(blockchain)

print("=== Blockchain-Based Ration Distribution System (Persistent Storage) ===")

while True:
    print("\nEnter ration details")

    ration_card_no = input("Ration Card Number: ")
    family_head = input("Family Head Name: ")
    card_type = input("Card Type (A/B): ")

    month = datetime.now().strftime("%B %Y")
    print(f"Distribution Period (Auto): {month}")

    shop_id = input("Ration Shop ID: ")

    try:
        rice = int(input("Rice (kg): "))
        wheat = int(input("Wheat (kg): "))
        sugar = int(input("Sugar (kg): "))
    except ValueError:
        print(
            "\n❌ ERROR: Invalid input! Quantities must be numbers. Transaction cancelled."
        )
        continue

    ration_data = {
        "ration_card_no": ration_card_no,
        "family_head": family_head,
        "card_type": card_type,
        "Items Distributed": {"rice_kg": rice, "wheat_kg": wheat, "sugar_kg": sugar},
        "Ration_Shop_ID": shop_id,
        "Distributed Month": month,
    }

    ration_manager.distribute_ration(ration_data)

    choice = input("\nDo you want to enter another transaction? (yes/no): ")
    if choice.lower() != "yes":
        break

print("\n=== Verified Blockchain Records ===")
blockchain.display_chain()

print("System Integrity Checked:", Validator.is_chain_valid(blockchain.chain))
