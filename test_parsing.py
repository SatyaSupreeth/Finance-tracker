import sys
from server import parse_sms

# Test Suite: SMS Templates
test_cases = [
    {
        "sms": "HDFC Bank Alert: Rs. 1,500.50 spent at SWIGGY on credit card ending 1234.",
        "expected": {
            "bank_name": "HDFC",
            "payment_mode": "CREDIT_CARD",
            "transaction_type": "DEBIT",
            "amount": 1500.50,
            "merchant": "SWIGGY",
            "category": "🍽️ Food & Dining"
        }
    },
    {
        "sms": "Your SBI A/c XX8899 has been debited by Rs.250.00 at Zomato by UPI Ref: 334511.",
        "expected": {
            "bank_name": "SBI",
            "payment_mode": "UPI/DEBIT_CARD",
            "transaction_type": "DEBIT",
            "amount": 250.00,
            "merchant": "Zomato",
            "category": "🍽️ Food & Dining"
        }
    },
    {
        "sms": "Axis Bank Alert: ₹ 1,200.00 spent at BLINKIT using Debit Card ending 4321.",
        "expected": {
            "bank_name": "Axis",
            "payment_mode": "UPI/DEBIT_CARD",
            "transaction_type": "DEBIT",
            "amount": 1200.00,
            "merchant": "BLINKIT",
            "category": "🛒 Groceries & Shopping"
        }
    },
    {
        "sms": "INR 350.00 received in your Paytm wallet from John Doe.",
        "expected": {
            "bank_name": "Paytm",
            "payment_mode": "UPI/DEBIT_CARD",
            "transaction_type": "CREDIT",
            "amount": 350.00,
            "merchant": "John Doe",
            "category": "🏷️ Uncategorized"
        }
    },
    {
        "sms": "SBI UPI Alert: Rs. 99.00 sent to OLA CAB on 02-06-2026.",
        "expected": {
            "bank_name": "SBI",
            "payment_mode": "UPI/DEBIT_CARD",
            "transaction_type": "DEBIT",
            "amount": 99.00,
            "merchant": "OLA CAB",
            "category": "🚗 Travel & Transport"
        }
    },
    {
        "sms": "Electricity Bill of Rs.4,200.00 paid to BESCOM using Credit Card ending 9999.",
        "expected": {
            "bank_name": "UNKNOWN",
            "payment_mode": "CREDIT_CARD",
            "transaction_type": "DEBIT",
            "amount": 4200.00,
            "merchant": "BESCOM",
            "category": "⚡ Bills & Utilities"
        }
    }
]

def run_tests():
    print("🧪 Running KharchuFi SMS Parsing Engine tests...\n")
    failed = 0
    
    for i, case in enumerate(test_cases, 1):
        sms_text = case["sms"]
        expected = case["expected"]
        parsed = parse_sms(sms_text)
        
        print(f"Test Case {i}: '{sms_text}'")
        
        case_failed = False
        for key, expected_val in expected.items():
            parsed_val = parsed.get(key)
            if parsed_val != expected_val:
                print(f"  ❌ Mismatch for '{key}': Expected '{expected_val}' ({type(expected_val).__name__}), Got '{parsed_val}' ({type(parsed_val).__name__})")
                case_failed = True
            else:
                print(f"  ✅ '{key}': {parsed_val}")
                
        if case_failed:
            failed += 1
            print("  🛑 RESULT: FAIL\n")
        else:
            print("  🟢 RESULT: PASS\n")
            
    print("-" * 50)
    if failed == 0:
        print("🏆 All parsing tests passed successfully!")
        sys.exit(0)
    else:
        print(f"💥 {failed} test case(s) failed parsing checks.")
        sys.exit(1)

if __name__ == "__main__":
    run_tests()
