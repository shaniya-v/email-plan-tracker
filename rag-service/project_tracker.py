"""
Enhanced Email Plan Tracker - Project Title Based Tracking
Tracks emails by project title, detects forwards, and sends summaries
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime
import logging
import json
import re
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Project Title Email Tracker", version="2.0.0")

# Pydantic models
class EmailData(BaseModel):
    messageId: Optional[str] = None
    subject: Optional[str] = None
    sender: Optional[str] = None
    recipients: List[str] = []
    content: Optional[str] = None
    cleanContent: Optional[str] = None
    inReplyTo: Optional[str] = None
    date: Optional[str] = None
    processedAt: str
    source: str

class ProjectData(BaseModel):
    projectTitle: str
    originalEmail: str  # Your email address
    managerEmail: Optional[str] = None
    createdAt: str
    status: str = "submitted"

class TrackingResult(BaseModel):
    projectTitle: Optional[str] = None
    isForwarded: bool = False
    forwardedTo: List[str] = []
    conversationSummary: Optional[str] = None
    statusUpdate: Optional[str] = None
    needsNotification: bool = False
    notificationMessage: Optional[str] = None
    emailSubject: Optional[str] = None
    emailBody: Optional[str] = None

# In-memory storage
tracked_projects: Dict[str, ProjectData] = {}
email_conversations: Dict[str, List[Dict]] = {}  # project_title -> list of emails
your_email = "vshaniya10@gmail.com"  # Your email (recipient/manager email)

# Email configuration
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
EMAIL_USER = "shaniya10052006@gmail.com"  # Your email
EMAIL_PASS = "your_app_password"  # You'll need to set this

@app.on_event("startup")
async def startup_event():
    """Initialize the service"""
    global email_conversations, tracked_projects
    email_conversations = {}  # Clear all conversation history
    tracked_projects = {}     # Clear all project data  
    logger.info("Starting Project Title Email Tracker... (Complete reset)")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "project_title_tracker"}

@app.post("/register-project")
async def register_project(project_data: ProjectData):
    """Register a new project for tracking"""
    try:
        tracked_projects[project_data.projectTitle.lower()] = project_data
        email_conversations[project_data.projectTitle.lower()] = []
        logger.info(f"Registered new project: {project_data.projectTitle}")
        return {"message": "Project registered successfully", "projectTitle": project_data.projectTitle}
    except Exception as e:
        logger.error(f"Error registering project: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/track-email", response_model=TrackingResult)
async def track_email(email_data: EmailData):
    """Track incoming email and detect project-related activity"""
    try:
        # Prevent feedback loops - skip our own automated emails and system emails
        if email_data.sender and (
            your_email.lower() in email_data.sender.lower() or 
            "project-email@system.com" in email_data.sender.lower() or
            "mailer-daemon" in email_data.sender.lower()
        ):
            logger.info(f"Skipping email from system/ourselves to prevent feedback loop: {email_data.sender}")
            return TrackingResult(
                projectTitle=None,
                needsNotification=False,
                notificationMessage="Skipped system/own email to prevent feedback loop"
            )
        
        # Step 1: Find project by title in subject or content
        project_title = find_project_title(email_data.subject, email_data.cleanContent)
        
        if not project_title:
            return TrackingResult(
                projectTitle=None,
                needsNotification=False,
                notificationMessage="No tracked project found in email"
            )
        
        # Step 2: Add email to conversation
        add_to_conversation(project_title, email_data)
        
        # Step 3: Check if this is a forward to senior authority
        is_forwarded, forwarded_to = detect_forward_to_senior(email_data)
        
        # Step 4: Generate conversation summary
        summary = generate_conversation_summary(project_title)
        
        # Step 5: Determine if notification needed
        needs_notification = should_send_notification(email_data, is_forwarded, project_title)
        
        notification_message = None
        if needs_notification:
            notification_message = create_notification_message(
                project_title, email_data, is_forwarded, forwarded_to, summary
            )
            
            # Send email notification
            await send_email_notification(notification_message, project_title)
        
        result = TrackingResult(
            projectTitle=project_title,
            isForwarded=is_forwarded,
            forwardedTo=forwarded_to,
            conversationSummary=summary,
            needsNotification=needs_notification,
            notificationMessage=notification_message
        )
        
        # Create result with clean subject and body for n8n
        result_dict = result.dict()
        result_dict['emailSubject'] = f"{project_title.title()} Project Update"
        result_dict['emailBody'] = create_simple_professional_summary(project_title, email_data, is_forwarded)
        result = TrackingResult(**result_dict)
        
        logger.info(f"Tracked email for project: {project_title}, forwarded: {is_forwarded}")
        return result
        
    except Exception as e:
        logger.error(f"Error tracking email: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

def find_project_title(subject: str, content: str) -> Optional[str]:
    """Find project title in email subject or content"""
    if not subject and not content:
        return None
    
    # Skip our own automated emails to prevent feedback loops
    subject_lower = (subject or "").lower()
    content_lower = (content or "").lower()
    
    # Check if this is our own automated notification
    feedback_indicators = [
        "automated by email project tracker",
        "automated by email project tr",  # truncated version
        "email plan tracker",
        "project update summary",
        "📧 conversation summary",
        "📝 latest activity",
        "🚀 - update",
        "🚀 event creator - update",
        "tracking status:",
        "this is an automated summary",
        "project-email@system.com"  # System email sender
    ]
    
    full_text_check = f"{subject_lower} {content_lower}"
    if any(indicator in full_text_check for indicator in feedback_indicators):
        print(f"Skipping automated email to prevent feedback loop: {subject}")
        return None
    
    full_text = f"{subject or ''} {content or ''}".lower()
    
    # Check against all registered projects
    for project_title in tracked_projects.keys():
        project_words = project_title.lower().split()
        
        # More flexible matching - check for key terms
        key_terms = []
        for word in project_words:
            if len(word) > 3:  # Skip short words like "and", "the", etc.
                key_terms.append(word)
        
        if not key_terms:
            key_terms = project_words  # Fallback to all words
        
        # Match if we find at least 60% of key terms
        matches = sum(1 for term in key_terms if term in full_text)
        match_ratio = matches / len(key_terms)
        
        if match_ratio >= 0.6:  # At least 60% of key terms found
            return project_title
        
        # Also check for common variations
        variations = {
            'e-commerce': ['ecommerce', 'e commerce', 'online store', 'web shop'],
            'website': ['web', 'site', 'application', 'app'],
            'development': ['develop', 'building', 'creating', 'making']
        }
        
        for key_term in key_terms:
            if key_term in variations:
                for variation in variations[key_term]:
                    if variation in full_text:
                        return project_title
    
    # If no registered project matches, use the email subject as the project title
    # This allows auto-tracking of emails without pre-registration
    if subject and subject.strip():
        logger.info(f"Auto-tracking email with subject as project title: {subject}")
        return subject.strip()
    
    return None

def add_to_conversation(project_title: str, email_data: EmailData):
    """Add email to project conversation history"""
    if project_title not in email_conversations:
        email_conversations[project_title] = []
    
    # Clean content to avoid recursive feedback
    clean_content = email_data.cleanContent or ""
    
    # Skip if content looks like our own notification (feedback loop prevention)
    if any(phrase in clean_content for phrase in [
        "📧 Conversation Summary", 
        "Project Update Summary", 
        "Automated by Email Project Tracker",
        "🚀", 
        "📝 Latest Activity"
    ]):
        print(f"Skipping feedback loop content for {project_title}")
        return
    
    # Limit content length to prevent huge summaries
    if len(clean_content) > 500:
        clean_content = clean_content[:500] + "..."
    
    email_conversations[project_title].append({
        "messageId": email_data.messageId,
        "subject": email_data.subject,
        "sender": email_data.sender,
        "recipients": email_data.recipients,
        "content": clean_content,
        "timestamp": email_data.date or email_data.processedAt,
        "isFromYou": email_data.sender and your_email.lower() in email_data.sender.lower()
    })

def detect_forward_to_senior(email_data: EmailData) -> tuple[bool, List[str]]:
    """Detect if email was forwarded to senior authorities"""
    if not email_data.cleanContent:
        return False, []
    
    content_lower = email_data.cleanContent.lower()
    
    # Look for forward indicators
    forward_indicators = [
        "forwarded message",
        "fwd:",
        "forwarding",
        "please review",
        "for your review",
        "escalating to",
        "sending to"
    ]
    
    has_forward_indicator = any(indicator in content_lower for indicator in forward_indicators)
    
    # Look for senior authority keywords
    senior_keywords = [
        "director",
        "vp",
        "vice president", 
        "executive",
        "senior",
        "head of",
        "chief",
        "ceo",
        "president",
        "manager" # could be senior manager
    ]
    
    # Check recipients for senior authority patterns
    forwarded_to = []
    if email_data.recipients:
        for recipient in email_data.recipients:
            recipient_lower = recipient.lower()
            if any(keyword in recipient_lower for keyword in senior_keywords):
                forwarded_to.append(recipient)
    
    # Also check content for mentions of forwarding to someone
    if has_forward_indicator:
        # Extract potential email addresses or names mentioned
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        mentioned_emails = re.findall(email_pattern, email_data.cleanContent or "")
        forwarded_to.extend(mentioned_emails)
    
    is_forwarded = has_forward_indicator or len(forwarded_to) > 0
    
    return is_forwarded, forwarded_to

def generate_conversation_summary(project_title: str) -> str:
    """Generate detailed conversation summary with actual content"""
    if project_title not in email_conversations:
        return "No conversation history found."
    
    emails = email_conversations[project_title]
    if not emails:
        return "No emails in conversation."
    
    # Enhanced summarization with actual content
    summary_parts = []
    
    # Get the latest 2-3 most important emails
    recent_emails = emails[-3:] if len(emails) > 3 else emails
    
    summary_parts.append(f"� TRACKING STATUS: {project_title.title()}")
    
    if emails:
        latest_email = emails[-1]
        
        # Show latest email details with content preview
        summary_parts.append(f"\n📝 Latest Activity:")
        summary_parts.append(f"From: {latest_email['sender']}")
        summary_parts.append(f"Subject: {latest_email['subject']}")
        
        # Include actual content (first 200 characters)
        content = latest_email.get('content', '')
        if content:
            content_preview = content[:200].strip()
            if len(content) > 200:
                content_preview += "..."
            summary_parts.append(f"Content: {content_preview}")
            
            # Extract key phrases from content
            key_phrases = extract_key_phrases(content)
            if key_phrases:
                summary_parts.append(f"Key Points: {', '.join(key_phrases[:5])}")
    
    # Detect overall status from all emails
    all_content = ' '.join([e.get('content', '') for e in emails]).lower()
    status = detect_status_from_content(all_content)
    if status:
        summary_parts.append(f"\n🔔 PROJECT STATUS: {status.upper()}")
        summary_parts.append(f"📌 Status Details: {get_status_explanation(status)}")
        
    # Show email flow (who sent what when)
    if len(emails) > 1:
        summary_parts.append(f"\n📈 Email Flow:")
        for i, email in enumerate(recent_emails):
            sender_name = email['sender'].split('@')[0] if '@' in email['sender'] else email['sender']
            summary_parts.append(f"{i+1}. {sender_name}: {email['subject']}")
    
    return '\n'.join(summary_parts)

def extract_key_phrases(content: str) -> List[str]:
    """Extract key phrases from email content"""
    if not content:
        return []
    
    # Simple keyword extraction
    important_words = []
    
    # Look for action words
    action_patterns = [
        r'\b(approved?|rejected?|accepted?|denied?)\b',
        r'\b(reviewing?|evaluating?|considering?)\b', 
        r'\b(implementing?|proceeding?|moving forward?)\b',
        r'\b(concerns?|issues?|problems?)\b',
        r'\b(budget|cost|timeline|deadline)\b'
    ]
    
    for pattern in action_patterns:
        matches = re.findall(pattern, content.lower())
        important_words.extend(matches)
    
    return list(set(important_words))

def detect_status_from_content(content: str) -> Optional[str]:
    """Detect project status from conversation content"""
    content_lower = content.lower()
    
    if any(word in content_lower for word in ["approved", "authorization granted", "green light"]):
        return "Approved"
    elif any(word in content_lower for word in ["rejected", "denied", "not approved"]):
        return "Rejected"
    elif any(word in content_lower for word in ["reviewing", "under review", "evaluating"]):
        return "Under Review"
    elif any(word in content_lower for word in ["concerns", "issues", "needs revision"]):
        return "Needs Revision"
    elif any(word in content_lower for word in ["implementing", "proceeding", "moving forward"]):
        return "In Progress"
    
    return None

def get_status_explanation(status: str) -> str:
    """Provide clear explanation for each status"""
    explanations = {
        "Approved": "✅ Your project has been approved and can proceed to next phase",
        "Rejected": "❌ Your project has been declined - review feedback for next steps", 
        "Under Review": "🔄 Your project is currently being evaluated by decision makers",
        "Needs Revision": "⚠️ Your project requires changes before approval",
        "In Progress": "🚀 Your project is actively being worked on"
    }
    return explanations.get(status, "📝 Project status is being tracked")

def create_simple_professional_summary(project_title: str, email_data: EmailData, is_forwarded: bool) -> str:
    """Create simple professional summary as requested by user"""
    lines = []
    
    # Get sender and recipient info
    sender = email_data.sender or "Unknown sender"
    recipients = email_data.recipients or []
    
    if is_forwarded:
        lines.append(f"Your project '{project_title.title()}' has been forwarded to senior management.")
        if recipients:
            lines.append(f"From {sender} to {', '.join(recipients)}")
    else:
        # Create the format user requested: "your project sent for review from X to Y"
        if recipients:
            lines.append(f"Your project '{project_title.title()}' sent for review from {sender} to {', '.join(recipients)}")
        else:
            lines.append(f"Update on your project '{project_title.title()}' from {sender}")
    
    lines.append("")
    
    # Create intelligent summary from email content without technical jargon
    if email_data.cleanContent:
        content = email_data.cleanContent.lower()
        activities = []
        
        # Detect what's happening in simple terms
        if any(word in content for word in ["budget", "allocated", "funding", "cost"]):
            activities.append("allocating budget")
        
        if any(word in content for word in ["tech stack", "technology", "framework", "technical", "api", "protocol"]):
            activities.append("deciding tech stacks")
            
        if any(word in content for word in ["approved", "green light", "authorization"]):
            activities.append("project approval process")
            
        if any(word in content for word in ["review", "evaluation", "assessment"]):
            activities.append("reviewing project details")
            
        if any(word in content for word in ["started", "initiated", "beginning", "implementation"]):
            activities.append("starting project implementation")
            
        if any(word in content for word in ["timeline", "deadline", "schedule"]):
            activities.append("planning project timeline")
            
        if any(word in content for word in ["team", "resources", "assignment"]):
            activities.append("organizing team resources")
            
        if any(word in content for word in ["forward", "next level", "advance", "progress"]):
            activities.append("advancing project to next phase")
            
        if any(word in content for word in ["improvement", "enhance", "upgrade", "optimize"]):
            activities.append("planning improvements")
        
        # Create natural sentence
        if activities:
            if len(activities) == 1:
                lines.append(f"For the project they are {activities[0]}.")
            elif len(activities) == 2:
                lines.append(f"For the project they are {activities[0]} and {activities[1]}.")
            else:
                lines.append(f"For the project they are {', '.join(activities[:-1])}, and {activities[-1]}.")
        else:
            lines.append("The project team is working on project updates.")
    
    return '\n'.join(lines)

def create_professional_email_body(project_title: str, email_data: EmailData, is_forwarded: bool, summary: str) -> str:
    """Create professional email body with intelligent summary (legacy function)"""
    # This function is kept for backward compatibility but now calls the simple version
    return create_simple_professional_summary(project_title, email_data, is_forwarded)

def should_send_notification(email_data: EmailData, is_forwarded: bool, project_title: str) -> bool:
    """Determine if notification should be sent"""
    # Send notification if:
    # 1. Email was forwarded to senior authority
    # 2. Email contains status update keywords
    # 3. Email is a reply to your project
    
    if is_forwarded:
        return True
    
    # Check if this is a status update
    if email_data.cleanContent:
        status_keywords = [
            "approved", "rejected", "review", "decision", 
            "feedback", "response", "update", "status"
        ]
        if any(keyword in email_data.cleanContent.lower() for keyword in status_keywords):
            return True
    
    # Check if you're in recipients (reply to you)
    if email_data.recipients and any(your_email.lower() in recipient.lower() for recipient in email_data.recipients):
        return True
    
    return False

def create_notification_message(project_title: str, email_data: EmailData, 
                              is_forwarded: bool, forwarded_to: List[str], 
                              summary: str) -> str:
    """Create notification message using the same clean format as email body"""
    # Use the same clean format as the email body
    return create_simple_professional_summary(project_title, email_data, is_forwarded)

async def send_email_notification(message: str, project_title: str):
    """Send email notification (you'll need to configure SMTP)"""
    try:
        # For now, just log the notification
        # You can implement actual email sending here
        logger.info(f"EMAIL NOTIFICATION for {project_title}:")
        logger.info(message)
        logger.info("-" * 50)
        
        # Uncomment and configure for actual email sending:
        # msg = MIMEMultipart()
        # msg['From'] = EMAIL_USER
        # msg['To'] = your_email
        # msg['Subject'] = f"Project Update: {project_title.title()}"
        # msg.attach(MIMEText(message, 'plain'))
        
        # server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        # server.starttls()
        # server.login(EMAIL_USER, EMAIL_PASS)
        # text = msg.as_string()
        # server.sendmail(EMAIL_USER, your_email, text)
        # server.quit()
        
    except Exception as e:
        logger.error(f"Failed to send email notification: {str(e)}")

@app.get("/projects")
async def list_projects():
    """List all tracked projects"""
    return {
        "projects": [
            {
                "projectTitle": project_title,
                "originalEmail": project.originalEmail,
                "status": project.status,
                "emailCount": len(email_conversations.get(project_title, [])),
                "createdAt": project.createdAt
            }
            for project_title, project in tracked_projects.items()
        ]
    }

@app.delete("/projects/clear")
async def clear_all_projects():
    """Clear all registered projects and conversation history"""
    global tracked_projects, email_conversations
    tracked_projects = {}
    email_conversations = {}
    return {"message": "All projects and conversation history cleared successfully"}

@app.delete("/project/{project_title}")
async def delete_project(project_title: str):
    """Delete a specific project and its conversation history"""
    project_key = project_title.lower()
    
    if project_key not in tracked_projects:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Remove project and its conversation history
    del tracked_projects[project_key]
    if project_key in email_conversations:
        del email_conversations[project_key]
    
    logger.info(f"Deleted project: {project_title}")
    return {"message": f"Project '{project_title}' deleted successfully"}

@app.get("/project/{project_title}/conversation")
async def get_conversation(project_title: str):
    """Get full conversation for a project"""
    project_key = project_title.lower()
    if project_key not in email_conversations:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return {
        "projectTitle": project_title,
        "conversation": email_conversations[project_key],
        "summary": generate_conversation_summary(project_key)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)