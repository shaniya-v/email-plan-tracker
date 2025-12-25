import sys
import os
sys.path.insert(0, os.path.join(os.getcwd(), 'rag-service'))

from project_tracker import create_simple_professional_summary, EmailData

# Test with different sender formats
test_cases = [
    {
        "sender": "John Doe <john.doe@company.com>",
        "expected": "John Doe"
    },
    {
        "sender": "jane.smith@company.com", 
        "expected": "jane.smith"
    },
    {
        "sender": "\"Mary Johnson\" <mary@company.com>",
        "expected": "Mary Johnson"
    },
    {
        "sender": None,
        "expected": "Unknown sender"
    }
]

for i, case in enumerate(test_cases):
    email_data = EmailData(
        messageId=f"test{i}",
        subject="Event Creator Project Update",
        sender=case["sender"],
        recipients=["shaniya10052006@gmail.com"],
        content="Project update content",
        cleanContent="event creator project needs review for next phase",
        processedAt="2025-09-27T18:00:00Z",
        source="gmail"
    )
    
    result = create_simple_professional_summary("event creator", email_data, False)
    print(f"=== Test {i+1}: {case['sender']} ===")
    print(result)
    print("=" * 50)
    print()