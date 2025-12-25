# Simple Project Registration Script
Write-Host "=== Email Project Tracker Registration ===" -ForegroundColor Green
Write-Host ""

# Prompt for project title
$projectTitle = Read-Host "Enter project title"

if ([string]::IsNullOrWhiteSpace($projectTitle)) {
    Write-Host "Error: Project title cannot be empty!" -ForegroundColor Red
    exit 1
}

# Create JSON payload
$jsonBody = @{
    projectTitle = $projectTitle
    originalEmail = "vshaniya10@gmail.com"
    createdAt = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ssZ")
} | ConvertTo-Json

# Register project
try {
    Write-Host "Registering project: $projectTitle" -ForegroundColor Yellow
    
    $response = Invoke-WebRequest -Uri "http://localhost:8000/register-project" -Method POST -Headers @{"Content-Type"="application/json"} -Body $jsonBody
    
    if ($response.StatusCode -eq 200) {
        Write-Host "✅ Project registered successfully!" -ForegroundColor Green
        Write-Host "Project: $projectTitle" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "Now n8n will detect emails containing this project title and send you summaries!" -ForegroundColor Yellow
    }
}
catch {
    Write-Host "❌ Error registering project: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Make sure the service is running: py project_tracker.py" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Press any key to exit..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")