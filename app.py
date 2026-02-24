from flask import Flask, render_template, request, jsonify
from blockchain import Blockchain
from ration_manager import RationManager
from validator import Validator
from datetime import datetime
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import io
from flask import send_file

app = Flask(__name__)
blockchain = Blockchain()
ration_manager = RationManager(blockchain)

sys_config = {"shop_id": "FPS-9988"}


@app.route("/api/config", methods=["GET", "POST"])
def manage_config():
    if request.method == "POST":
        sys_config["shop_id"] = request.json.get("shop_id", sys_config["shop_id"])
        return jsonify({"success": True, "shop_id": sys_config["shop_id"]})
    return jsonify(sys_config)


@app.route("/api/stats/chart")
def get_chart():
    blockchain.reload()
    total_rice = 0
    total_wheat = 0
    total_sugar = 0

    for block in blockchain.chain:
        if isinstance(block.data, dict) and "Items Distributed" in block.data:
            items = block.data["Items Distributed"]
            total_rice += items.get("rice_kg", 0)
            total_wheat += items.get("wheat_kg", 0)
            total_sugar += items.get("sugar_kg", 0)

    items = ["Rice", "Wheat", "Sugar"]
    values = [total_rice, total_wheat, total_sugar]

    plt.figure(figsize=(8, 5))
    plt.bar(items, values, color=["#2dd4bf", "#fbbf24", "#ef4444"])
    plt.title("Total Distribution Volume (kg)", color="white")

    plt.gca().set_facecolor("#161b2e")
    plt.gcf().set_facecolor("#161b2e")
    plt.tick_params(axis="x", colors="white")
    plt.tick_params(axis="y", colors="white")
    for spine in plt.gca().spines.values():
        spine.set_edgecolor("#252840")

    img = io.BytesIO()
    plt.savefig(img, format="png", bbox_inches="tight")
    img.seek(0)
    plt.close()
    return send_file(img, mimetype="image/png")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/blockchain", methods=["GET"])
def get_blockchain():
    blockchain.reload()
    chain_data = []
    for i in range(len(blockchain.chain)):
        block = blockchain.chain[i]

        is_block_valid = True
        if block.hash != block.calculate_hash():
            is_block_valid = False

        if i > 0:
            previous_block = blockchain.chain[i - 1]
            if block.previous_hash != previous_block.hash:
                is_block_valid = False

        chain_data.append(
            {
                "index": block.index,
                "timestamp": datetime.fromtimestamp(block.timestamp).strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "data": block.data,
                "previous_hash": block.previous_hash,
                "hash": block.hash,
                "is_valid": is_block_valid,
            }
        )
    return jsonify(
        {"chain": chain_data, "is_valid": Validator.is_chain_valid(blockchain.chain)}
    )


@app.route("/api/distribute", methods=["POST"])
def distribute():
    blockchain.reload()
    data = request.json

    required = [
        "ration_card_no",
        "family_head",
        "card_type",
        "rice",
        "wheat",
        "sugar",
        "shop_id",
    ]
    for field in required:
        if field not in data:
            return jsonify(
                {"success": False, "message": f"Missing field: {field}"}
            ), 400

    month = datetime.now().strftime("%B %Y")

    ration_data = {
        "ration_card_no": data["ration_card_no"],
        "family_head": data["family_head"],
        "card_type": data["card_type"],
        "Items Distributed": {
            "rice_kg": data["rice"],
            "wheat_kg": data["wheat"],
            "sugar_kg": data["sugar"],
        },
        "Ration_Shop_ID": data["shop_id"],
        "Distributed Month": month,
    }

    if not Validator.is_valid_ration_card(
        ration_data["ration_card_no"], ration_data["family_head"]
    ):
        return jsonify(
            {
                "success": False,
                "message": "REJECTED: Identity mismatch for existing ration card.",
            }
        ), 400

    if Validator.is_already_distributed(
        blockchain.chain,
        ration_data["ration_card_no"],
        ration_data["Distributed Month"],
    ):
        return jsonify(
            {
                "success": False,
                "message": f"REJECTED: Ration already distributed for card {ration_data['ration_card_no']} in {ration_data['Distributed Month']}.",
            }
        ), 400

    blockchain.add_block(ration_data)
    return jsonify(
        {
            "success": True,
            "message": "SUCCESS: Ration distributed and recorded on the blockchain.",
        }
    )


@app.route("/api/stats", methods=["GET"])
def get_stats():
    blockchain.reload()
    total_blocks = len(blockchain.chain)
    total_cards = len(Validator.load_cards())

    total_rice = 0
    total_wheat = 0
    total_sugar = 0

    for block in blockchain.chain:
        if isinstance(block.data, dict) and "Items Distributed" in block.data:
            items = block.data["Items Distributed"]
            total_rice += items.get("rice_kg", 0)
            total_wheat += items.get("wheat_kg", 0)
            total_sugar += items.get("sugar_kg", 0)

    return jsonify(
        {
            "total_transactions": total_blocks - 1,
            "total_cards": total_cards,
            "total_rice": total_rice,
            "total_wheat": total_wheat,
            "total_sugar": total_sugar,
            "integrity": Validator.is_chain_valid(blockchain.chain),
        }
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True, port=5000)
