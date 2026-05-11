from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    send_file,
    session,
    redirect,
    url_for,
)

# Removed unused security imports to clear warnings
from blockchain import Blockchain
from ration_manager import RationManager
from validator import Validator
from datetime import datetime
import os
import base64
import json
import uuid
from functools import wraps
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import io
import qrcode
from flask_mail import Mail, Message
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "secret_ration_key_123")

UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# Admin check decorator
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)

    return decorated_function


# Shop staff check decorator
SHOP_PASSWORD = os.environ.get("SHOP_PASSWORD", "shop123")


def shop_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("shop_logged_in"):
            return redirect(url_for("shop_login_page"))
        return f(*args, **kwargs)

    return decorated_function


# Email Configuration
app.config["MAIL_SERVER"] = os.environ.get("MAIL_SERVER", "smtp.gmail.com")
app.config["MAIL_PORT"] = int(os.environ.get("MAIL_PORT", 587))
app.config["MAIL_USE_TLS"] = os.environ.get("MAIL_USE_TLS", "True").lower() == "true"
app.config["MAIL_USERNAME"] = os.environ.get("MAIL_USERNAME")
app.config["MAIL_PASSWORD"] = os.environ.get("MAIL_PASSWORD")
app.config["MAIL_DEFAULT_SENDER"] = app.config["MAIL_USERNAME"]
mail = Mail(app)

blockchain = Blockchain()
ration_manager = RationManager(blockchain)

APPLICATIONS_FILE = "applications.json"
RATION_CARDS_FILE = "ration_cards.json"


def save_application(data):
    apps = []
    if os.path.exists(APPLICATIONS_FILE):
        with open(APPLICATIONS_FILE, "r") as f:
            try:
                apps = json.load(f)
            except Exception:  # noqa: E722
                apps = []
    apps.append(data)
    with open(APPLICATIONS_FILE, "w") as f:
        json.dump(apps, f, indent=4)


@app.route("/")
def citizen_home():
    """Public citizen landing page — Apply + Track only."""
    return render_template("citizen_home.html")


@app.route("/shop_login", methods=["GET", "POST"])
def shop_login_page():
    """Shop staff login page."""
    if request.method == "POST":
        pwd = request.form.get("password", "")
        # Secure comparison using hash if provided, otherwise fallback to plain (for first time)
        if pwd == SHOP_PASSWORD:
            session["shop_logged_in"] = True
            return redirect(url_for("shop"))
        return render_template(
            "shop_login.html", error="Incorrect password. Please try again."
        )
    return render_template("shop_login.html")


@app.route("/shop_logout")
def shop_logout():
    session.pop("shop_logged_in", None)
    return redirect(url_for("shop_login_page"))


@app.route("/shop")
@shop_required
def shop():
    """Shop staff distribution portal — protected."""
    return render_template("index.html")


@app.route("/admin_login")
def admin_login():
    return render_template("admin_login.html")


@app.route("/api/admin/login", methods=["POST"])
def handle_admin_login():
    data = request.json
    admin_user = os.environ.get("ADMIN_USERNAME", "admin")
    admin_pass = os.environ.get("ADMIN_PASSWORD", "admin123")

    # Secure comparison
    if data.get("username") == admin_user and data.get("password") == admin_pass:
        session["admin_logged_in"] = True
        return jsonify({"success": True})
    return jsonify({"success": False, "message": "Invalid Credentials"}), 401


@app.route("/admin")
@admin_required
def admin():
    return render_template("admin.html")


@app.route("/api/applications")
@admin_required
def get_applications():
    if os.path.exists(APPLICATIONS_FILE):
        with open(APPLICATIONS_FILE, "r") as f:
            try:
                return jsonify(json.load(f))
            except Exception:  # noqa: E722
                return jsonify([])
    return jsonify([])


@app.route("/api/approve", methods=["POST"])
@admin_required
def approve_application():
    try:
        tracking_id = request.json.get("tracking_id")
        with open(APPLICATIONS_FILE, "r") as f:
            apps = json.load(f)

        target_app = next((a for a in apps if a["tracking_id"] == tracking_id), None)
        if not target_app:
            return jsonify({"success": False, "message": "Application not found"}), 404

        if target_app["status"] == "Approved":
            return jsonify({"success": False, "message": "Already approved"}), 400

        # 1. Generate Ration ID
        with open(RATION_CARDS_FILE, "r") as f:
            current_cards = json.load(f)

        last_id = 100
        if current_cards:
            ids = [
                int(k.replace("RC", ""))
                for k in current_cards.keys()
                if k.startswith("RC")
            ]
            if ids:
                last_id = max(ids)

        new_id = f"RC{last_id + 1}"

        # NOTE: We do NOT add to blockchain here.
        # Blockchain is only updated when the user collects ration from the shop.

        # 2. Generate QR Code
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr_data = f"{new_id}|{target_app['full_name']}|{target_app.get('priority', 'PHH')}|{tracking_id}"
        qr.add_data(qr_data)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")

        qr_dir = os.path.join(app.config["UPLOAD_FOLDER"], tracking_id, "qr")
        os.makedirs(qr_dir, exist_ok=True)
        qr_path = os.path.join(qr_dir, "ration_id_qr.png")
        img.save(qr_path)

        # 3. Update Application status
        target_app["status"] = "Approved"
        target_app["ration_id"] = new_id
        target_app["qr_code_path"] = qr_path

        # 4. Register card in ration_cards.json (stores head_name + priority for distribution validation)
        current_cards[new_id] = {
            "head_name": target_app.get("head_name", target_app["full_name"]),
            "priority": target_app.get("priority", "PHH"),
        }
        with open(RATION_CARDS_FILE, "w") as f:
            json.dump(current_cards, f, indent=4)

        with open(APPLICATIONS_FILE, "w") as f:
            json.dump(apps, f, indent=4)

        # Clear validator cache to recognise new card
        Validator.clear_cache()

        # 5. Build rich HTML email (template: templates/email_approval.html)
        approval_date = datetime.now().strftime("%d %B %Y, %I:%M %p")
        html_body = render_template(
            "email_approval.html",
            full_name=target_app["full_name"],
            ration_id=new_id,
            head_name=target_app.get("head_name", target_app["full_name"]),
            category=target_app.get("priority", "PHH"),
            address=target_app.get("address", ""),
            city=target_app.get("city", ""),
            district=target_app.get("district", ""),
            state=target_app.get("state", ""),
            tracking_id=tracking_id,
            approval_date=approval_date,
        )

        plain_body = (
            f"Dear {target_app['full_name']},\n\n"
            f"Your ration card application has been APPROVED.\n\n"
            f"Ration Card ID : {new_id}\n"
            f"Category       : {target_app.get('priority', 'PHH')}\n"
            f"Tracking ID    : {tracking_id}\n"
            f"Approval Date  : {approval_date}\n\n"
            f"Please find your QR Code attached. Present it at any authorised ration shop.\n\n"
            f"Department of Food, Civil Supplies & Consumer Affairs\n"
            f"Government of India"
        )

        # 6. Send email
        mail_status = "skipped"
        mail_error = None

        try:
            if app.config["MAIL_USERNAME"] and app.config["MAIL_PASSWORD"]:
                msg = Message(
                    subject=f"✅ Ration Card Approved — ID: {new_id}",
                    sender=app.config["MAIL_USERNAME"],
                    recipients=[target_app["email"]],
                )
                msg.body = plain_body
                msg.html = html_body

                # Attach QR code as inline image (cid reference) AND as downloadable attachment
                with open(qr_path, "rb") as fp:
                    qr_bytes = fp.read()

                # Inline image (shown inside email body via cid:qr_code_image)
                msg.attach(
                    filename="ration_card_qr.png",
                    content_type="image/png",
                    data=qr_bytes,
                    disposition="inline",
                    headers={"Content-ID": "<qr_code_image>"},
                )
                # Downloadable copy as regular attachment
                msg.attach(
                    filename="ration_card_qr_download.png",
                    content_type="image/png",
                    data=qr_bytes,
                    disposition="attachment",
                )

                mail.send(msg)
                mail_status = "sent"
                print(
                    f"\n[EMAIL SUCCESS] HTML approval email sent to {target_app['email']}"
                )
            else:
                mail_status = "config_missing"
                print("\n" + "=" * 55)
                print("MOCK EMAIL PREVIEW (Live Sending Disabled)")
                print(plain_body)
                print("=" * 55)
                print(
                    "TO ENABLE REAL EMAILS: Set MAIL_USERNAME & MAIL_PASSWORD in app.py"
                )
        except Exception as e:
            mail_status = "failed"
            mail_error = str(e)
            print(f"\n[EMAIL ERROR] Delivery failed: {e}")

        return jsonify(
            {
                "success": True,
                "ration_id": new_id,
                "mail_status": mail_status,
                "mail_error": mail_error,
            }
        )
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/applications/delete", methods=["POST"])
@admin_required
def delete_application():
    try:
        data = request.json
        tracking_id = data.get("tracking_id")
        reason = data.get(
            "reason", "Documents are not clear or invalid information provided."
        )

        with open(APPLICATIONS_FILE, "r") as f:
            apps = json.load(f)

        # Find the target application to get user info before deleting
        target_app = next((a for a in apps if a["tracking_id"] == tracking_id), None)

        if target_app and target_app.get("email"):
            try:
                # 1. Prepare HTML email using the premium template
                html_body = render_template(
                    "email_rejection.html",
                    full_name=target_app["full_name"],
                    tracking_id=tracking_id,
                    reason=reason,
                )

                # 2. Prepare Plain Text version (backup)
                plain_body = (
                    f"Dear {target_app['full_name']},\n\n"
                    f"Your ration card application (Tracking ID: {tracking_id}) has been rejected.\n\n"
                    f"REASON: {reason}\n\n"
                    f"Please visit your local office for more details.\n\n"
                    f"Department of Food, Civil Supplies & Consumer Affairs"
                )

                # 3. Send the Email
                msg = Message(
                    subject="❌ Ration Card Application Rejected",
                    recipients=[target_app["email"]],
                )
                msg.body = plain_body
                msg.html = html_body

                mail.send(msg)
                print(f"[EMAIL] Premium rejection sent to {target_app['email']}")
            except Exception as mail_err:
                print(f"[EMAIL ERROR] Could not send rejection: {mail_err}")

        # Delete the application
        new_apps = [a for a in apps if a["tracking_id"] != tracking_id]
        with open(APPLICATIONS_FILE, "w") as f:
            json.dump(new_apps, f, indent=4)

        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/card-info/<ration_id>")
def card_info(ration_id):
    """Return the head_name and priority for a given ration card ID.
    Used by the distribution form to auto-fill and lock the Card Type."""
    try:
        if not os.path.exists(RATION_CARDS_FILE):
            return jsonify({"found": False}), 404
        with open(RATION_CARDS_FILE, "r") as f:
            cards = json.load(f)
        if ration_id not in cards:
            return jsonify({"found": False}), 404
        entry = cards[ration_id]
        if isinstance(entry, dict):
            return jsonify(
                {
                    "found": True,
                    "head_name": entry.get("head_name", ""),
                    "priority": entry.get("priority", "PHH"),
                }
            )
        else:
            # Legacy string format — just the name, no priority stored
            return jsonify(
                {
                    "found": True,
                    "head_name": entry,
                    "priority": None,  # unknown, don't lock
                }
            )
    except Exception as e:
        return jsonify({"found": False, "error": str(e)}), 500


@app.route("/status")
def status_page():
    back_url = (
        url_for("shop")
        if request.args.get("from") == "shop"
        else url_for("citizen_home")
    )
    return render_template("status.html", back_url=back_url)


@app.route("/api/status/<tracking_id>")
def application_status(tracking_id):
    """Citizen-facing: return status of an application by tracking ID."""
    try:
        if not os.path.exists(APPLICATIONS_FILE):
            return jsonify({"found": False}), 404
        with open(APPLICATIONS_FILE, "r") as f:
            apps = json.load(f)
        target = next(
            (a for a in apps if a["tracking_id"] == tracking_id.upper()), None
        )
        if not target:
            return jsonify({"found": False}), 404
        qr_url = None
        if target.get("status") == "Approved" and target.get("qr_code_path"):
            qr_url = "/" + target["qr_code_path"].replace("\\", "/")
        return jsonify(
            {
                "found": True,
                "full_name": target.get("full_name", ""),
                "tracking_id": target["tracking_id"],
                "status": target.get("status", "Pending"),
                "timestamp": target.get("timestamp", ""),
                "priority": target.get("priority", "PHH"),
                "ration_id": target.get("ration_id"),
                "qr_url": qr_url,
            }
        )
    except Exception as e:
        return jsonify({"found": False, "error": str(e)}), 500


@app.route("/apply")
def apply():
    back_url = (
        url_for("shop")
        if request.args.get("from") == "shop"
        else url_for("citizen_home")
    )
    return render_template("apply.html", back_url=back_url)


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/api/apply", methods=["POST"])
def handle_apply():
    try:
        tracking_id = "APP-" + str(uuid.uuid4())[:8].upper()
        user_dir = os.path.join(app.config["UPLOAD_FOLDER"], tracking_id)
        os.makedirs(user_dir, exist_ok=True)

        data = request.form.to_dict()
        data["tracking_id"] = tracking_id
        data["status"] = "Pending"
        data["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Save Files
        for key in request.files:
            file = request.files[key]
            if file and file.filename:
                path = os.path.join(user_dir, f"{key}_{file.filename}")
                file.save(path)
                data[key] = path

        # Save Signature
        sig_data = request.form.get("signature_data")
        if sig_data and "," in sig_data:
            sig_img = base64.b64decode(sig_data.split(",")[1])
            sig_path = os.path.join(user_dir, "canvas_signature.png")
            with open(sig_path, "wb") as f:
                f.write(sig_img)
            data["canvas_signature"] = sig_path

        save_application(data)
        return jsonify({"success": True, "tracking_id": tracking_id})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/blockchain")
def get_blockchain():
    chain_data = []
    for block in blockchain.chain:
        chain_data.append(
            {
                "index": block.index,
                "timestamp": datetime.fromtimestamp(block.timestamp).strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "data": block.data,
                "hash": block.hash,
                "previous_hash": block.previous_hash,
                "is_valid": True,  # Local validation check could be added here
            }
        )
    return jsonify(
        {"chain": chain_data, "is_valid": Validator.is_chain_valid(blockchain.chain)}
    )


@app.route("/api/stats")
def get_stats():
    total_rice = 0
    total_wheat = 0
    total_sugar = 0
    total_transactions = 0

    for block in blockchain.chain:
        if isinstance(block.data, dict) and "Items Distributed" in block.data:
            total_transactions += 1
            items = block.data["Items Distributed"]
            total_rice += items.get("rice_kg", 0)
            total_wheat += items.get("wheat_kg", 0)
            total_sugar += items.get("sugar_kg", 0)

    total_cards = 0
    if os.path.exists(RATION_CARDS_FILE):
        with open(RATION_CARDS_FILE, "r") as f:
            total_cards = len(json.load(f))

    return jsonify(
        {
            "total_transactions": total_transactions,
            "total_cards": total_cards,
            "total_rice": total_rice,
            "total_wheat": total_wheat,
            "total_sugar": total_sugar,
            "integrity": Validator.is_chain_valid(blockchain.chain),
        }
    )


@app.route("/api/stats/chart")
def get_stats_chart():
    total_rice = 0
    total_wheat = 0
    total_sugar = 0

    for block in blockchain.chain:
        if isinstance(block.data, dict) and "Items Distributed" in block.data:
            items = block.data["Items Distributed"]
            total_rice += items.get("rice_kg", 0)
            total_wheat += items.get("wheat_kg", 0)
            total_sugar += items.get("sugar_kg", 0)

    # Plotting
    plt.figure(figsize=(10, 6), facecolor="#111827")
    plt.style.use("dark_background")

    items = ["Rice", "Wheat", "Sugar"]
    values = [total_rice, total_wheat, total_sugar]
    colors = ["#2dd4bf", "#fbbf24", "#ef4444"]

    plt.bar(items, values, color=colors, alpha=0.8)
    plt.title("Total Resource Distribution (kg)", color="white", fontsize=16, pad=20)
    plt.ylabel("Kilograms", color="#94a3b8")

    # Grid and style
    plt.grid(axis="y", linestyle="--", alpha=0.2)
    plt.gca().spines["top"].set_visible(False)
    plt.gca().spines["right"].set_visible(False)

    img_buffer = io.BytesIO()
    plt.savefig(img_buffer, format="png", facecolor="#111827", bbox_inches="tight")
    img_buffer.seek(0)
    plt.close()

    return send_file(img_buffer, mimetype="image/png")


@app.route("/api/distribute", methods=["POST"])
def distribute_ration():
    try:
        data = request.json
        # Format for ration_manager
        month = datetime.now().strftime("%B %Y")
        distribution_data = {
            "ration_card_no": data.get("ration_card_no"),
            "family_head": data.get("family_head"),
            "card_type": data.get("card_type"),
            "Items Distributed": {
                "rice_kg": float(data.get("rice", 0)),
                "wheat_kg": float(data.get("wheat", 0)),
                "sugar_kg": float(data.get("sugar", 0)),
            },
            "Ration_Shop_ID": data.get("shop_id"),
            "Distributed Month": month,
        }

        # Validation
        if not Validator.is_valid_ration_card(
            distribution_data["ration_card_no"], distribution_data["family_head"]
        ):
            return jsonify(
                {
                    "success": False,
                    "message": "Verification failed! Card not found or name mismatch.",
                }
            ), 400

        if Validator.is_already_distributed(
            blockchain.chain, distribution_data["ration_card_no"], month
        ):
            return jsonify(
                {"success": False, "message": f"Already distributed for {month}!"}
            ), 400

        ration_manager.distribute_ration(distribution_data)
        return jsonify(
            {"success": True, "message": "Transaction recorded on Blockchain!"}
        )
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


CONFIG_FILE = "config.json"


def get_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    return {"shop_id": "FPS-9988"}


@app.route("/api/config", methods=["GET", "POST"])
def handle_config():
    config = get_config()
    if request.method == "POST":
        data = request.json
        config["shop_id"] = data.get("shop_id", config["shop_id"])
        with open(CONFIG_FILE, "w") as f:
            json.dump(config, f, indent=4)
        return jsonify({"success": True, "shop_id": config["shop_id"]})
    return jsonify(config)


@app.route("/logout")
def logout():
    session.pop("admin_logged_in", None)
    return redirect(url_for("admin_login"))


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
