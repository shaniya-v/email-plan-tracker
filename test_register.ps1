# Test script to register the kanchana project
$projectTitle = "kanchana"

$jsonBody = @{
    projectTitle = $projectTitle
    originalEmail = "vshaniya10@gmail.com"
    createdAt = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ssZ")
} | ConvertTo-Json

Write-Host "Registering project: $projectTitle"
Write-Host "JSON Body: $jsonBody"

try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/register-project" -Method POST -Headers @{"Content-Type"="application/json"} -Body $jsonBody
    Write-Host "Status Code: $($response.StatusCode)"
    Write-Host "Response: $($response.Content)"
}
catch {
    Write-Host "Error: $($_.Exception.Message)"
}
