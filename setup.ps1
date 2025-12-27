# Setup Script for Supply Chain Risk Assessment System
# Run this after creating virtual environment

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Supply Chain Risk Assessment - Setup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if virtual environment exists
if (-Not (Test-Path ".venv")) {
    Write-Host "❌ Virtual environment not found." -ForegroundColor Red
    Write-Host "Creating virtual environment..." -ForegroundColor Yellow
    python -m venv .venv
    Write-Host "✅ Virtual environment created" -ForegroundColor Green
}

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& .\.venv\Scripts\Activate.ps1

# Install dependencies
Write-Host ""
Write-Host "Installing dependencies..." -ForegroundColor Yellow
pip install --upgrade pip
pip install -r requirements.txt

Write-Host ""
Write-Host "✅ Installation complete!" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Copy .env.example to .env" -ForegroundColor White
Write-Host "  2. Add your API keys to .env" -ForegroundColor White
Write-Host "     - NEWSAPI_KEY (get from https://newsapi.org)" -ForegroundColor White
Write-Host "     - GROQ_API_KEY (get from https://console.groq.com)" -ForegroundColor White
Write-Host "  3. Run: python main.py --query 'your query here'" -ForegroundColor White
Write-Host ""
Write-Host "Example:" -ForegroundColor Cyan
Write-Host "  python main.py --query 'Tesla factory fire impact on production'" -ForegroundColor White
Write-Host ""
