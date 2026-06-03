# 💸 KharchuFi: Local, Automated Expense Tracker & Dashboard

KharchuFi is a **100% private, offline, local financial tracking system** designed to run entirely on your Android mobile device. 

The system operates by intercepting incoming bank transaction SMS notifications on your phone, parsing key details (e.g., amount, merchant, transaction type, bank, card/UPI account), writing them into a local SQLite relational database, and displaying the results on a beautiful, interactive Streamlit mobile dashboard.

---

## 🏗️ Repository Layout
- `db_manager.py`: Shared database helper. Initialises schemas, inserts records, handles inline categories edits, and runs the pure-Python PBKDF2-SHA256 authenticated encrypted backup/restore engines.
- `server.py`: Local Flask webhook API server listening on `http://localhost:5000/sms_webhook` that parses transaction SMS bodies.
- `dashboard.py`: Streamlit mobile-optimised web dashboard for budget visualization, analytics, manual cash forms, ledger editing, and backups.
- `config.json`: Configuration store that persists your monthly spending target ceiling.
- `requirements.txt`: Python package dependency declarations.
- `test_parsing.py`: Parsing verification testing suite.

---

## 📱 Android Installation & Setup Guide (Step-by-Step)

To deploy KharchuFi offline on your Android device, you will need two free apps: **Termux** (to host the local servers) and **MacroDroid** (or Tasker) to intercept SMS alerts.

### 1. Set Up Termux (Python Environment)
1. **Download Termux**: Do **NOT** download Termux from Google Play (its version is outdated and doesn't support updates). Download the latest apk package from [F-Droid Termux page](https://f-droid.org/en/packages/termux/) or the [GitHub Releases page](https://github.com/termux/termux-app/releases).
2. **Update repositories**: Open Termux and run:
   ```bash
   pkg update && pkg upgrade -y
   ```
3. **Install Build Tools & Python**: Streamlit and Pandas compile components from source. Install compilation libraries:
   ```bash
   pkg install python clang make ndk-sysroot libffi openssl -y
   ```
4. **Grant Storage Permission**: Allow Termux to read/write backup files on your internal storage:
   ```bash
   termux-setup-storage
   ```
   *(This creates a `~/storage` shortcut folder mapped to your phone's main storage)*
5. **Install Python Packages**:
   ```bash
   pip install -r requirements.txt
   ```

---

### 2. Configure SMS Interceptor (MacroDroid)
MacroDroid is a free automation utility on the Google Play Store:
1. Open MacroDroid, click **Add Macro** and name it `KharchuFi SMS Sync`.
2. **Trigger**:
   - Tap `+` -> **SMS Received** -> **Any Number** (or select specific bank sender addresses).
3. **Action**:
   - Tap `+` -> **HTTP Request (or HTTP POST)**:
     - **Method**: `POST`
     - **URL**: `http://localhost:5000/sms_webhook`
     - **Content Type**: `application/json`
     - **Request Body**:
       ```json
       {
         "raw_sms": "{sms_message}"
       }
       ```
       *(Note: `{sms_message}` is a local variable in MacroDroid that evaluates to the body text of the received text message)*
4. Save the Macro. Ensure MacroDroid is granted SMS read permission and background battery optimizations are turned off.

---

## ⚙️ Running KharchuFi locally on your phone

To launch the backend API and the visualization frontend dashboard inside Termux:

### Start the Webhook Backend:
```bash
python server.py
```
This runs the Flask server on `http://localhost:5000` listening for webhooks from MacroDroid.

### Start the Dashboard frontend (in a separate Termux window/tab):
```bash
streamlit run dashboard.py --server.port 8501
```
Now, open your mobile browser (e.g. Chrome, Firefox) and navigate to:
```
http://localhost:8501
```
*Tip: Add this URL to your phone's Home Screen for one-click access.*

---

## 🛡️ Authentication & Backup Encryption
KharchuFi stores all transactions in the local binary file `kharchufi.db`. 

Because standard cryptography libraries can be difficult to build on Android due to missing C headers, KharchuFi embeds a **pure-Python Authenticated Encryption Engine (Encrypt-then-MAC)**:
- **Key Derivation**: PBKDF2-HMAC-SHA256 with 100,000 iterations and a cryptographically random 16-byte salt, deriving a 32-byte key from your backup password.
- **Encryption**: SHA-256 in Counter Mode (CTR) generates a stream cipher using a random 12-byte IV.
- **Authentication**: HMAC-SHA256 generates a 32-byte message authentication tag over the ciphertext.

This protects your transaction logs with military-grade privacy. A backup file cannot be decrypted or tampered with without knowing your exact backup password.
