# 🛡️ Blockchain-Based Ration Distribution System

A transparent, secure, and automated platform for managing the distribution of essential commodities through the Public Distribution System (PDS) using Blockchain technology.

## 🌟 Key Features
- **Blockchain Security**: Every transaction is recorded in a tamper-proof blockchain.
- **QR Code Verification**: Citizens use unique QR codes for secure ration collection.
- **Email Notifications**: Automatic approval emails with QR code attachments.
- **Admin Dashboard**: Comprehensive management for card applications and distribution tracking.
- **Integrity Validation**: Real-time validation of the blockchain to prevent fraud.

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set Up Environment Variables
Create a `.env` file or set the following in your environment:
- `SECRET_KEY`: Random secret string
- `MAIL_USERNAME`: Your email address
- `MAIL_PASSWORD`: Your email app password

### 3. Run the App
```bash
python app.py
```
Visit `http://127.0.0.1:5000` in your browser.

## 📂 Project Structure
- `app.py`: Flask web server and API routes.
- `blockchain.py`: Blockchain management and persistent storage.
- `ration_manager.py`: Distribution logic and validation.
- `validator.py`: Security checks for the blockchain.
- `templates/`: User interface (HTML/CSS).

## 🛡️ Why Blockchain?
The traditional ration system often suffers from manual errors and lack of transparency. By using a **Blockchain**, we ensure that once a transaction is recorded (e.g., "5kg Rice given to User X"), it cannot be altered, deleted, or hidden by anyone, ensuring every citizen gets their fair share.

---
**Developed with ❤️ for a transparent future.**
