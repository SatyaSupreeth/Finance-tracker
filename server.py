from flask import Flask, request, jsonify
import re
import db_manager

app = Flask(__name__)

# Initialize database schema on startup
db_manager.init_db()

def parse_sms(raw_sms: str):
    """
    Parses debit and credit SMS transaction alerts for Indian bank templates.
    Extracts transaction type, amount, bank, payment mode, merchant, and auto-categorizes.
    """
    # Normalize whitespaces
    text = " ".join(raw_sms.split())
    text_lower = text.lower()
    
    # 1. Transaction Identification
    debit_keywords = ['debited', 'spent', 'paid', 'sent to', 'vpa info', 'transaction alert', 'used at', 'withdrawn', 'payment to', 'successful transfer']
    credit_keywords = ['credited', 'received', 'added to a/c', 'deposited', 'refunded', 'added to wallet']
    
    has_debit = any(kw in text_lower for kw in debit_keywords)
    has_credit = any(kw in text_lower for kw in credit_keywords)
    
    if has_debit and not has_credit:
        transaction_type = "DEBIT"
    elif has_credit and not has_debit:
        transaction_type = "CREDIT"
    elif has_debit and has_credit:
        # If both appear (e.g. reversal/refund message), find which is the final state
        # Usually, credits appear later in the message or represent the final action
        if text_lower.rfind("credited") > text_lower.rfind("debited") or text_lower.rfind("received") > text_lower.rfind("debited"):
            transaction_type = "CREDIT"
        else:
            transaction_type = "DEBIT"
    else:
        transaction_type = "DEBIT"  # Strict constraint fallback
        
    # 2. Amount Extraction
    # Matches patterns like Rs. 500, INR 1,500.50, ₹100, Rs.2000 etc.
    amount_pattern = r'(?:Rs\.?|INR|₹|Rs)\s*([0-9,]+(?:\.[0-9]{2})?)'
    amount_match = re.search(amount_pattern, text, re.IGNORECASE)
    
    amount = 0.0
    if amount_match:
        amount_str = amount_match.group(1).replace(",", "")
        try:
            amount = float(amount_str)
        except ValueError:
            pass
            
    # 3. Bank Extraction
    bank_name = "UNKNOWN"
    bank_keywords = {
        "HDFC": ["hdfc"],
        "Axis": ["axis"],
        "SBI": ["sbi", "state bank"],
        "Paytm": ["paytm"],
        "ICICI": ["icici"],
        "PNB": ["pnb", "punjab national"],
        "BOB": ["bob", "bank of baroda"],
        "Kotak": ["kotak"],
        "IDFC": ["idfc"],
        "IndusInd": ["indusind"],
        "PhonePe": ["phonepe"],
        "Google Pay": ["gpay", "google pay"]
    }
    for bank, kws in bank_keywords.items():
        if any(kw in text_lower for kw in kws):
            bank_name = bank
            break
            
    # 4. Account / Payment Mode Separation
    payment_mode = "UPI/DEBIT_CARD"
    if "debit card" in text_lower:
        payment_mode = "UPI/DEBIT_CARD"
    elif any(kw in text_lower for kw in ["credit card", "cc ending", "card ending", "card xxxx"]):
        payment_mode = "CREDIT_CARD"
        
    # 5. Merchant Extraction
    # Looks for matches after prepositions: "at [Merchant]", "to [Merchant]", "paid to [Merchant]"
    merchant = "Unknown"
    merchant_patterns = [
        r'(?:at|to|paid to|sent to|spent on)\s+([A-Za-z0-9\s&*_\-\.\']+?)(?:\s+by|\s+on|\s+using|\s+Ref|\s+UPI|\s+A/c|\.|$|date)',
        r'transfer to\s+([A-Za-z0-9\s&*_\-\.\']+?)(?:\s+ref|\s+upi|\.|$)',
        r'from\s+([A-Za-z0-9\s&*_\-\.\']+?)(?:\s+on|\s+by|\s+using|\s+Ref|\.|$|date)'
    ]
    for pattern in merchant_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            extracted = match.group(1).strip()
            # Clean up extracted merchant name
            if extracted and len(extracted) > 1:
                # Remove common trailing terms that regex might grab
                extracted_cleaned = re.split(r'\s+(?:using|on|via|ref|upi|bank|card|ending)\b', extracted, flags=re.IGNORECASE)[0]
                merchant = extracted_cleaned.strip()
                break
                
    # 6. Auto-Categorization
    category = "🏷️ Uncategorized"
    merchant_lower = merchant.lower()
    
    categories_map = {
        "🍽️ Food & Dining": ['swiggy', 'zomato', 'eats', 'restaurant', 'dhaba', 'pizza', 'burger', 'cafe', 'starbucks', 'kfc', 'mcdonald', 'food'],
        "🛒 Groceries & Shopping": ['blinkit', 'instamart', 'zepto', 'bigbasket', 'dmart', 'amazon', 'flipkart', 'myntra', 'grocery', 'supermarket', 'retail', 'shopper', 'mart'],
        "🚗 Travel & Transport": ['ola', 'uber', 'rapido', 'hpcl', 'bpcl', 'irctc', 'bus', 'metro', 'train', 'cab', 'auto', 'taxi', 'fuel', 'petrol', 'shell', 'cng'],
        "⚡ Bills & Utilities": ['bescom', 'jio', 'airtel', 'netflix', 'hotstar', 'bill', 'electricity', 'water', 'wifi', 'broadband', 'mobile', 'recharge', 'rent', 'insurance']
    }
    
    for cat_name, keywords in categories_map.items():
        if any(kw in merchant_lower for kw in keywords):
            category = cat_name
            break
            
    return {
        "bank_name": bank_name,
        "payment_mode": payment_mode,
        "transaction_type": transaction_type,
        "amount": amount,
        "merchant": merchant,
        "category": category
    }

@app.route('/sms_webhook', methods=['POST'])
def sms_webhook():
    """API endpoint to receive raw SMS transaction logs, parse, and store them."""
    data = request.get_json()
    if not data:
        return jsonify({"status": "error", "message": "No JSON payload provided"}), 400
        
    # Check for raw SMS string key names: 'raw_sms' or 'message'
    raw_sms = data.get("raw_sms") or data.get("message")
    if not raw_sms:
        return jsonify({"status": "error", "message": "Missing key 'raw_sms' or 'message' in JSON payload"}), 400
        
    try:
        # Parse SMS text content
        parsed = parse_sms(raw_sms)
        
        # Save into SQLite database
        db_manager.insert_transaction(
            raw_sms=raw_sms,
            bank_name=parsed["bank_name"],
            payment_mode=parsed["payment_mode"],
            transaction_type=parsed["transaction_type"],
            amount=parsed["amount"],
            merchant=parsed["merchant"],
            category=parsed["category"]
        )
        
        return jsonify({
            "status": "success",
            "message": "SMS processed successfully",
            "parsed_data": parsed
        }), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": f"Server processing error: {str(e)}"}), 500

if __name__ == '__main__':
    # Listen on all interfaces on port 5000 (accessible via localhost on-device)
    app.run(host='0.0.0.0', port=5000, debug=True)
