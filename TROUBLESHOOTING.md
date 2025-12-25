# 🔧 Email Tracker - Troubleshooting Guide

## Issue: Emails Being Skipped with "Skipped system/own email to prevent feedback loop"

### What Was Happening
When an email from **Shaniya** (`shaniya10052006@gmail.com`) was sent to your inbox, the system was treating it as a "system email" and skipping it.

**Root Cause:** The backend was configured with `your_email = "shaniya10052006@gmail.com"`, but that's actually the **sender's email**, not the **recipient/manager email**.

### Response You Were Getting
```json
{
  "projectTitle": null,
  "isForwarded": false,
  "forwardedTo": [],
  "conversationSummary": null,
  "statusUpdate": null,
  "needsNotification": false,
  "notificationMessage": "Skipped system/own email to prevent feedback loop",
  "emailSubject": null,
  "emailBody": null
}
```

### ✅ The Fix Applied

**Changed in `project_tracker.py` (line 54):**
```python
# BEFORE:
your_email = "shaniya10052006@gmail.com"  # Your email

# AFTER:
your_email = "vshaniya10@gmail.com"  # Your email (recipient/manager email)
```

**Changed in `register-project.ps1` (line 18):**
```powershell
# BEFORE:
originalEmail = "shaniya10052006@gmail.com"

# AFTER:
originalEmail = "vshaniya10@gmail.com"
```

### 📝 How to Complete Setup

Now that the email has been corrected, you need to:

1. **Register your project "kanchana"** using the registration script:
   ```powershell
   cd C:\email-plan-tracker
   .\register-project.ps1
   ```
   When prompted, enter: `kanchana`

2. **Restart the service** (if it's running):
   ```powershell
   # Kill the old process and restart
   cd C:\email-plan-tracker\rag-service
   py project_tracker.py
   ```

### ✨ What Will Happen Now

Once registered, when emails arrive with "kanchana" in the subject/content:

1. ✅ Email will **NOT be skipped** (feedback loop prevention is now correct)
2. ✅ Email will be **matched to the "kanchana" project**
3. ✅ You'll receive a response like:
   ```json
   {
     "projectTitle": "kanchana",
     "isForwarded": false,
     "forwardedTo": [],
     "conversationSummary": "📧 TRACKING STATUS: Kanchana...",
     "statusUpdate": null,
     "needsNotification": false,
     "notificationMessage": null,
     "emailSubject": "Kanchana Project Update",
     "emailBody": "Your project 'Kanchana' sent for review from Shaniya <shaniya10052006@gmail.com> to vshaniya10@gmail.com"
   }
   ```

### 🔍 Key Configuration Points

| Component | Email | Purpose |
|-----------|-------|---------|
| **Sender** | `shaniya10052006@gmail.com` | Person sending project updates |
| **Recipient/Manager** | `vshaniya10@gmail.com` | You (receives tracking updates) |
| **Your System Email** | `vshaniya10@gmail.com` | Set in `project_tracker.py` |

### 🚀 Testing the Fix

Test with the registration script:
```powershell
# 1. Register the project
.\register-project.ps1
# Enter: kanchana

# 2. Verify it was registered
curl http://localhost:8000/projects

# 3. The response should show:
# {
#   "projects": [
#     {
#       "projectTitle": "kanchana",
#       "originalEmail": "vshaniya10@gmail.com",
#       "status": "submitted",
#       "emailCount": 0,
#       "createdAt": "..."
#     }
#   ]
# }
```

### 📞 Common Issues

| Issue | Solution |
|-------|----------|
| Still getting "Skipped system/own email" | Make sure you restarted `project_tracker.py` |
| Project not found in email | Verify project title exactly matches what's in the email |
| n8n not receiving responses | Check service is running on `http://localhost:8000` |

---

**Need help?** Check that:
1. Backend service is running
2. Project is registered with correct title
3. Email contains the project title
4. `your_email` in code matches your recipient email (vshaniya10@gmail.com)
