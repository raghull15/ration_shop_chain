from validator import Validator


class RationManager:
    def __init__(self, blockchain):
        self.blockchain = blockchain

    def issue_ration_card(self, ration_id, holder_name):
        data = {
            "type": "CARD_ISSUANCE",
            "ration_id": ration_id,
            "holder_name": holder_name,
        }
        self.blockchain.add_block(data)
        print(f"✅ SUCCESS: Ration card {ration_id} issued and recorded on blockchain.")

    def distribute_ration(self, data):

        if not Validator.is_valid_ration_card(
            data["ration_card_no"], data["family_head"]
        ):
            print("❌ REJECTED: Identity mismatch for existing ration card.")
            return

        if Validator.is_already_distributed(
            self.blockchain.chain, data["ration_card_no"], data["Distributed Month"]
        ):
            print(
                f"❌ REJECTED: Ration already distributed for card {data['ration_card_no']} in {data['Distributed Month']}."
            )
            return

        self.blockchain.add_block(data)
        print("✅ SUCCESS: Ration distributed and recorded on the blockchain.")
