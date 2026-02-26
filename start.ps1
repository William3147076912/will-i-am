$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "[1/2] Installing dependencies..."
python -m pip install -r requirements.txt

Write-Host "[2/2] Starting app..."
streamlit run app.py

