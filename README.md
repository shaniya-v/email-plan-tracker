# 📧 Email Project Tracker - Simple Usage Guide

## 🚀 Quick Start

### 1. Start the Service
```powershell
cd C:\email-plan-tracker\rag-service
py project_tracker.py
```
Service runs on: http://localhost:8000

### 2. Register a Project
```powershell
cd C:\email-plan-tracker
.\register-project.ps1
```
Then enter your project title when prompted.

### 3. n8n Is Already Set Up!
- Your manual n8n workflow is ready
- HTTP node points to: `http://localhost:8000/track-email`
- Just make sure the service is running

## 🔄 How It Works

1. **You send email** with project title → n8n detects it
2. **Manager forwards** to senior authority → n8n catches it  
3. **RAG analyzes** content and detects status
4. **You receive** clean summary email with project updates

## 📁 Project Structure
```
C:\email-plan-tracker\
├── rag-service/
│   ├── project_tracker.py    # Main backend service (RAG + API)
│   └── requirements.txt      # Dependencies  
├── register-project.ps1     # Easy project registration
└── README.md               # This guide
```

## 🛠️ Commands

- **Health Check**: `curl http://localhost:8000/health`
- **List Projects**: `curl http://localhost:8000/projects`  
- **Clear Projects**: `Invoke-WebRequest -Uri "http://localhost:8000/projects/clear" -Method DELETE`

## 💡 Tips

- Use clear, specific project titles
- Your n8n workflow is already configured manually
- Keep the backend service running for n8n to work
- Check service logs if emails aren't being tracked

That's it! Simple and effective email project tracking! 🎯