import sqlite3
import os
import hashlib
import hmac
from datetime import datetime

DB_NAME = "kharchufi.db"

def init_db(db_path=DB_NAME):
    """Initializes the SQLite database and transactions table if it doesn't exist."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            raw_sms TEXT,
            bank_name TEXT,
            payment_mode TEXT,
            transaction_type TEXT,
            amount REAL,
            merchant TEXT,
            category TEXT
        )
    """)
    conn.commit()
    conn.close()

def get_connection(db_path=DB_NAME):
    """Returns a connection to the SQLite database."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def insert_transaction(raw_sms, bank_name, payment_mode, transaction_type, amount, merchant, category, timestamp=None, db_path=DB_NAME):
    """Inserts a new transaction record into the database."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    
    if timestamp:
        cursor.execute("""
            INSERT INTO transactions (timestamp, raw_sms, bank_name, payment_mode, transaction_type, amount, merchant, category)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (timestamp, raw_sms, bank_name, payment_mode, transaction_type, amount, merchant, category))
    else:
        cursor.execute("""
            INSERT INTO transactions (raw_sms, bank_name, payment_mode, transaction_type, amount, merchant, category)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (raw_sms, bank_name, payment_mode, transaction_type, amount, merchant, category))
        
    conn.commit()
    conn.close()

def update_transaction_category(transaction_id, new_category, db_path=DB_NAME):
    """Updates the category of an existing transaction by ID."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE transactions
        SET category = ?
        WHERE id = ?
    """, (new_category, transaction_id))
    conn.commit()
    conn.close()

# ==========================================
# PURE-PYTHON AUTHENTICATED ENCRYPTION
# ==========================================

def _sha256_ctr_crypt(data: bytes, key: bytes, iv: bytes) -> bytes:
    """Encrypts/decrypts data using SHA-256 in Counter Mode (CTR) keystream generation."""
    result = bytearray()
    block_size = 32  # SHA-256 output block size
    counter = 0
    
    for i in range(0, len(data), block_size):
        # Keystream block counter = IV (12 bytes) + counter (4 bytes)
        counter_bytes = iv + counter.to_bytes(4, byteorder='big')
        keystream_block = hashlib.sha256(key + counter_bytes).digest()
        
        # XOR the chunk of plaintext/ciphertext with keystream block
        chunk = data[i:i+block_size]
        for b, k in zip(chunk, keystream_block):
            result.append(b ^ k)
        counter += 1
        
    return bytes(result)

def encrypt_database(password: str, db_path=DB_NAME, backup_path="kharchufi_backup.enc"):
    """
    Encrypts the SQLite binary database using a pure-Python authenticated stream cipher.
    Saves an encrypted file containing: [SALT (16B)] [IV (12B)] [HMAC (32B)] [CIPHERTEXT]
    """
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"Database file {db_path} not found.")
        
    # Read raw database binary content
    with open(db_path, 'rb') as f:
        plaintext = f.read()
        
    # Generate cryptographic random parameters
    salt = os.urandom(16)
    iv = os.urandom(12)
    
    # Derive key using PBKDF2-HMAC-SHA256 (100,000 iterations for security)
    key = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000)
    
    # Encrypt database content
    ciphertext = _sha256_ctr_crypt(plaintext, key, iv)
    
    # Generate HMAC (MAC-then-Encrypt or Encrypt-then-MAC)
    # We do Encrypt-then-MAC for ciphertext integrity verification.
    mac = hmac.new(key, ciphertext, hashlib.sha256).digest()
    
    # Write components to backup path
    with open(backup_path, 'wb') as f:
        f.write(salt)       # 16 bytes
        f.write(iv)         # 12 bytes
        f.write(mac)        # 32 bytes
        f.write(ciphertext) # Variable bytes

def decrypt_database(password: str, backup_path="kharchufi_backup.enc", db_path=DB_NAME):
    """
    Decrypts the encrypted database backup file, verifying authenticity.
    Replaces the local SQLite database if password is correct.
    """
    if not os.path.exists(backup_path):
        raise FileNotFoundError(f"Backup file {backup_path} not found.")
        
    with open(backup_path, 'rb') as f:
        salt = f.read(16)
        iv = f.read(12)
        mac = f.read(32)
        ciphertext = f.read()
        
    if len(salt) < 16 or len(iv) < 12 or len(mac) < 32:
        raise ValueError("Backup file is corrupted or formatted incorrectly.")
        
    # Derive key using identical PBKDF2 settings
    key = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000)
    
    # Compute integrity MAC
    computed_mac = hmac.new(key, ciphertext, hashlib.sha256).digest()
    
    # Authenticate key/password (constant-time verification)
    if not hmac.compare_digest(mac, computed_mac):
        raise ValueError("Incorrect backup password or corrupted backup file.")
        
    # Decrypt if integrity is verified
    plaintext = _sha256_ctr_crypt(ciphertext, key, iv)
    
    # Write database back to local storage
    with open(db_path, 'wb') as f:
        f.write(plaintext)
