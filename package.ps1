$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$zipName = "will-i-am-deploy.zip"
if (Test-Path $zipName) {
    Remove-Item $zipName -Force
}

$include = @(
    "app.py",
    "requirements.txt",
    "README.md",
    "DEPLOY.md",
    "Dockerfile",
    ".dockerignore",
    "start.bat",
    "start.ps1"
)

Compress-Archive -Path $include -DestinationPath $zipName -Force
Write-Host "Package created: $zipName"

