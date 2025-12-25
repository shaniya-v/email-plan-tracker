import sys
import os
sys.path.insert(0, os.path.join(os.getcwd(), 'rag-service'))

from project_tracker import create_simple_professional_summary, create_notification_message, EmailData

# Test the updated functions
email_data = EmailData(
    messageId="test123",
    subject="Student Management System - Email Update",
    sender="colleague@company.com",
    recipients=["shaniya10052006@gmail.com"],
    content="event creator using google API and mcp protocol and connecting it with GPT seems pretty good, so lets forward this project to next level and in the project plan some state needs improvement",
    cleanContent="event creator using google API and mcp protocol and connecting it with GPT seems pretty good, so lets forward this project to next level and in the project plan some state needs improvement",
    processedAt="2025-09-27T18:10:00Z",
    source="gmail"
)

print("=== FIXED EMAIL FORMAT ===")
print("Subject: Event Creator Project Update")
print("Body:")
body = create_simple_professional_summary("event creator", email_data, False)
print(body)
print()
print("Notification Message:")
notification = create_notification_message("event creator", email_data, False, [], "")
print(notification)
print("==========================")