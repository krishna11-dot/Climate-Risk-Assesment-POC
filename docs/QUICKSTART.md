# Quick Start Guide - Supply Chain Risk Assessment System

## Step 1: Install Dependencies

```bash
# Make sure you're in the project directory
cd Supply_Chain_POC

# Create virtual environment (optional but recommended)
python -m venv .venv

# Activate virtual environment
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Windows CMD:
.venv\Scripts\activate.bat
# Linux/Mac:
source .venv/bin/activate

# Install all dependencies
pip install -r requirements.txt
```

## Step 2: Get API Keys

You need 2 API keys (1 required, 1 optional):

### Required: NewsAPI Key
1. Go to: https://newsapi.org/register
2. Sign up for free account
3. Copy your API key

### Required: Groq API Key
1. Go to: https://console.groq.com
2. Sign up for free account
3. Go to "API Keys" section
4. Create new key and copy it

### Optional: OpenRouter API Key
1. Go to: https://openrouter.ai
2. Sign up
3. Get API key from settings

## Step 3: Configure API Keys

**OPTION A: Using .env file (Recommended)**

```bash
# Copy the example file
cp .env.example .env

# Edit .env file and replace the placeholders:
# - Replace "your_newsapi_key_here" with your actual NewsAPI key
# - Replace "your_groq_api_key_here" with your actual Groq key
# - Replace "your_openrouter_api_key_here" with OpenRouter key (if using)
```

Your `.env` file should look like:
```
NEWSAPI_KEY=a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6
GROQ_API_KEY=gsk_abc123def456...
OPENROUTER_API_KEY=sk-or-v1-xyz789...
```

**OPTION B: Using environment variables**

Windows PowerShell:
```powershell
$env:NEWSAPI_KEY="your_actual_newsapi_key"
$env:GROQ_API_KEY="your_actual_groq_key"
$env:OPENROUTER_API_KEY="your_actual_openrouter_key"
```

Linux/Mac:
```bash
export NEWSAPI_KEY="your_actual_newsapi_key"
export GROQ_API_KEY="your_actual_groq_key"
export OPENROUTER_API_KEY="your_actual_openrouter_key"
```

## Step 4: Verify Installation

Run the test suite to make sure everything works:

```bash
pytest
```

You should see tests passing. If any fail, check your API keys and dependencies.

## Step 5: Run Your First Analysis

```bash
# Simple query
python main.py analyze "semiconductor shortage automotive industry"

# Expected output:
# - News articles retrieved
# - Risk categories identified
# - Specialist reports from relevant domains
# - Synthesis with recommendations
# - Overall risk assessment
```

## Common First-Time Issues

### Issue: "GROQ_API_KEY not found in environment variables"
**Solution:** 
- Make sure you created `.env` file (not `.env.example`)
- Check that API keys are set correctly in `.env`
- No spaces around the `=` sign
- No quotes around the key values (unless they're part of the key)

### Issue: "ModuleNotFoundError"
**Solution:**
- Make sure virtual environment is activated (you should see `.venv` in your prompt)
- Run: `pip install -r requirements.txt` again

### Issue: "NewsAPIException: Invalid API key"
**Solution:**
- Verify your NewsAPI key at https://newsapi.org/account
- Make sure you copied the entire key
- Free tier is limited to 100 requests/day

### Issue: No results or empty analysis
**Solution:**
- Check your query is related to supply chain topics
- System validates scope (queries must be about supply chain, logistics, manufacturing, etc.)
- Try more specific queries like "port congestion china" or "chip factory fire"

## Example Queries to Try

```bash
# Natural disasters
python main.py analyze "earthquake impact on taiwan semiconductor"

# Operational issues
python main.py analyze "port congestion los angeles supply chain"

# Regulatory
python main.py analyze "eu carbon border tax manufacturing"

# Facility incidents
python main.py analyze "fire at chip manufacturing plant"

# Cybersecurity
python main.py analyze "ransomware attack logistics company"
```

## Advanced Usage

### Using Reflection Pattern
```bash
python main.py analyze "your query" --patterns specialist,reflection
```

### Using Chain-of-Thought
```bash
python main.py analyze "your query" --patterns cot
```

### Save Results to File
```bash
python main.py analyze "your query" --output results.json
```

### View Metrics
```bash
python main.py metrics
```

## Project Structure Overview

```
Supply_Chain_POC/
├── .env                    # YOUR API KEYS (create from .env.example)
├── .env.example           # Template
├── main.py                # CLI interface - START HERE
├── requirements.txt       # Dependencies
├── config/                # Configuration files
├── src/                   # Source code
│   ├── agents/           # Specialist agents
│   ├── evaluation/       # Validation
│   ├── tools/            # News & risk tools
│   └── llm_engine.py     # LLM abstraction
└── tests/                # Test suite
```

## Next Steps

1. Read `README.md` for comprehensive documentation
2. Check `PROJECT_SUMMARY.md` for implementation details
3. Explore `config/` to customize behavior
4. Run tests: `pytest tests/` to understand validation
5. Try different queries and patterns

## Getting Help

- Check logs: `logs/supply_chain_risk.log`
- Run tests: `pytest -v` for detailed output
- Review `README.md` troubleshooting section
- Check `PROJECT_SUMMARY.md` for architecture details

## Summary

You're now ready to use the Supply Chain Risk Assessment system!

Quick command reference:
```bash
# Basic analysis
python main.py analyze "your supply chain query"

# Run tests
pytest

# View metrics
python main.py metrics

# Get help
python main.py --help
```

Happy analyzing!
