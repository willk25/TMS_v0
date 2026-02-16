"""Test script for email parser."""
from parser import EmailParser

# Test cases
test_cases = [
    {
        'subject': '[EXTERNAL] Columbus, OH to Lafayette, IN for 02/10',
        'body': 'Pick Up: Columbus, OH\nDrop Off: Lafayette, IN\nTrip Miles: 235 mi\nFrom load posted on DAT',
        'expected_pickup': 'Columbus, OH',
        'expected_delivery': 'Lafayette, IN'
    },
    {
        'subject': 'Load Inquiry',
        'body': 'Pickup: Columbus OH\nDelivery: Lafayette IN',
        'expected_pickup': 'Columbus OH',
        'expected_delivery': 'Lafayette IN'
    },
    {
        'subject': '',
        'body': 'From: Columbus, OH\nTo: Lafayette, IN',
        'expected_pickup': 'Columbus, OH',
        'expected_delivery': 'Lafayette, IN'
    }
]

parser = EmailParser()

print("Testing Email Parser\n" + "="*50)

for i, test in enumerate(test_cases, 1):
    print(f"\nTest {i}:")
    print(f"Subject: {test['subject']}")
    print(f"Body: {test['body']}")
    
    result = parser.parse(test['subject'], test['body'])
    
    print(f"Parsed Pickup: {result.get('pickup')}")
    print(f"Parsed Delivery: {result.get('delivery')}")
    print(f"Expected Pickup: {test['expected_pickup']}")
    print(f"Expected Delivery: {test['expected_delivery']}")
    
    pickup_match = result.get('pickup', '').lower().replace(',', '').strip() == test['expected_pickup'].lower().replace(',', '').strip()
    delivery_match = result.get('delivery', '').lower().replace(',', '').strip() == test['expected_delivery'].lower().replace(',', '').strip()
    
    if pickup_match and delivery_match:
        print("✓ PASS")
    else:
        print("✗ FAIL")

print("\n" + "="*50)
print("\nTesting Pricing Extraction\n" + "="*50)

pricing_tests = [
    ('I can do this for $800', 800),
    ('My rate is $1,200', 1200),
    ('$950 dollars', 950),
    ('1000$', 1000),
    ('No pricing mentioned', None)
]

for text, expected in pricing_tests:
    result = parser.extract_pricing(text)
    print(f"Text: {text}")
    print(f"Extracted: ${result if result else 'None'}")
    print(f"Expected: ${expected if expected else 'None'}")
    if result == expected:
        print("✓ PASS")
    else:
        print("✗ FAIL")
    print()
