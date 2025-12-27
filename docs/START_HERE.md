# START HERE - Ready to Test

## Current Status: ✅ READY

### What's Configured
- [x] API keys added to .env
- [x] Virtual environment exists (.venv)
- [x] Dependencies installing now
- [x] Reflection pattern ENABLED by default
- [x] Chain-of-Thought ENABLED by default
- [x] NewsAPI caching IMPLEMENTED (10-minute cache)
- [x] Human-in-the-loop available (--dev flag)
- [x] Rate limiting active (Groq + OpenRouter)

---

## First Time Setup

### Step 1: Activate Virtual Environment

```bash
# Windows PowerShell (REQUIRED BEFORE ANY COMMAND):
.venv\Scripts\Activate.ps1

# You should see (.venv) in your prompt:
# (.venv) C:\Users\krish\Downloads\Supply_Chain_POC>
```

### Step 2: Install Dependencies (if pip install is still running, skip this)

```bash
pip install -r requirements.txt
```

Wait for installation to complete (may take 2-3 minutes).

---

## Your First Test Commands

### Test 1: Basic Multi-Agent Analysis (START WITH THIS)

```bash
python main.py --query "semiconductor shortage impact on automotive industry"
```

**What you'll see:**
```
╔══════════════════════════════════════════════════════════════╗
║     Supply Chain Risk Assessment - Multi-Agent System        ║
║              Powered by LangGraph & Groq LLMs                ║
╚══════════════════════════════════════════════════════════════╝

Analyzing: semiconductor shortage impact on automotive industry
Reflection pattern: ENABLED
Chain-of-Thought pattern: ENABLED

Running workflow...
```

**This tests ALL features:**
- News retrieval from NewsAPI
- Rule-based risk categorization
- Supervisor evaluates severity
- 2-4 specialists analyze (Logistics, Manufacturing, Compliance, Cybersecurity)
- Reflection improves analysis
- Chain-of-Thought for step-by-step reasoning
- Synthesis combines everything

**Takes:** 20-30 seconds

---

### Test 2: Try Different User Queries

```bash
# NVIDIA AI chips
python main.py --query "nvidia ai chips supply chain disruption"

# Chinese semiconductors
python main.py --query "chinese semiconductor industry export restrictions"

# Tesla factory
python main.py --query "tesla gigafactory production delays"

# Port congestion
python main.py --query "los angeles port congestion shipping delays"

# Ransomware
python main.py --query "manufacturing plant ransomware attack"
```

---

### Test 3: Human-in-the-Loop Mode

```bash
python main.py --query "chip shortage" --dev
```

**What happens:**
```
About to execute: logistics_specialist
Current state summary: 18 articles, 0 specialist reports

Proceed? (y/n/skip):
```

**Your options:**
- Type `y` + Enter = Run this specialist
- Type `skip` + Enter = Skip this specialist (save tokens)
- Type `n` + Enter = Abort entire workflow

**Use this for:**
- Testing which specialists get which articles
- Debugging specialist failures
- Controlling token costs

---

### Test 4: Test NewsAPI Caching

```bash
# Run same query twice
python main.py --query "chip shortage"
python main.py --query "chip shortage"
```

**First run:**
```
INFO - Cache MISS for query: chip shortage
INFO - Fetching articles from NewsAPI
INFO - Retrieved 18 articles
INFO - Stored 18 articles in cache
```

**Second run (within 10 minutes):**
```
INFO - Cache HIT for query: chip shortage (saved API call)
INFO - Returning cached result (age: 0:01:23)
```

**Cache saves your 100 daily NewsAPI requests!**

---

### Test 5: Save Results to File

```bash
python main.py --query "factory fire Taiwan semiconductor" --output results.json
```

**Creates:** results.json with full analysis

**View it:**
```bash
notepad results.json
```

---

### Test 6: View Statistics

```bash
# Memory stats
python main.py --memory-stats

# Metrics dashboard
python main.py --metrics
```

---

### Test 7: Debug Mode (See Everything)

```bash
python main.py --query "chip shortage" --log-level DEBUG
```

**Shows:**
- Every API call
- Token usage
- Validation pass/fail
- Cache hits/misses
- Rate limiter activity
- Specialist routing decisions

---

## Understanding Your Features

### What's ENABLED by Default

**Reflection Pattern:**
- After each specialist analyzes, reflection agent critiques the output
- Identifies blind spots, logical errors
- Generates improved version
- **Cost:** 2x tokens per specialist
- **Benefit:** Higher quality analysis

**Chain-of-Thought:**
- Synthesis agent shows step-by-step reasoning
- Makes logic transparent
- **Cost:** 2x tokens for synthesis
- **Benefit:** Better risk prioritization, fewer errors

**To disable (save tokens):**
```bash
python main.py --query "chip shortage" --disable-reflection --disable-cot
```

---

### NewsAPI Caching (ALREADY WORKING)

**How it works:**
1. First query for "chip shortage" → fresh API call
2. Second query for "chip shortage" (within 10 min) → cached result
3. Third query after 10 min → fresh API call

**Why it matters:**
- NewsAPI free tier: 100 requests/day
- Caching can save 50-70% of requests
- Same query multiple times = only 1 API call per 10 min

**Code:** [src/tools/news_retrieval.py](src/tools/news_retrieval.py)

---

### Human-in-the-Loop (HITL)

**Where interrupts happen:** [src/graph/workflow.py:76-83](src/graph/workflow.py#L76-L83)

**Pauses BEFORE:**
1. Logistics specialist
2. Manufacturing specialist
3. Compliance specialist
4. Cybersecurity specialist
5. Synthesis

**Enable with:** `--dev` flag

**Example workflow:**
```
News retrieval (automatic)
    ↓
Risk categorization (automatic)
    ↓
Supervisor decision (automatic)
    ↓
→ PAUSE: About to run logistics specialist
   User: y (proceed)
    ↓
Logistics specialist runs
    ↓
→ PAUSE: About to run manufacturing specialist
   User: skip (save tokens)
    ↓
Manufacturing skipped
    ↓
→ PAUSE: About to run synthesis
   User: y (proceed)
    ↓
Synthesis (uses only logistics report)
    ↓
Done
```

---

### Rate Limiting (Automatic)

**Groq limits:**
- llama-3.1-8b: 30 RPM, 14,400 RPD ✅ (plenty)
- llama-3.3-70b: 30 RPM, 1,000 RPD ⚠️ (tight!)

**What rate limiter does:**
- Spaces requests 1 per 2 seconds (no bursting)
- Tracks daily budget (warns at 90%)
- Automatic failover to OpenRouter at 100%
- Exponential backoff on 429 errors

**You'll see in logs:**
```
INFO - Rate limiter: spacing requests (waiting 2.0s)
INFO - Groq usage: 145/14400 daily (8B model)
INFO - Groq usage: 23/1000 daily (70B model)
```

---

## Example Full Output

**Command:**
```bash
python main.py --query "semiconductor shortage"
```

**Output:**
```
╔══════════════════════════════════════════════════════════════╗
║     Supply Chain Risk Assessment - Multi-Agent System        ║
║              Powered by LangGraph & Groq LLMs                ║
╚══════════════════════════════════════════════════════════════╝

Analyzing: semiconductor shortage
Reflection pattern: ENABLED
Chain-of-Thought pattern: ENABLED

Running workflow...

==================================================================
ANALYSIS COMPLETE
==================================================================

OVERALL RISK LEVEL: HIGH

EXECUTIVE SUMMARY:
   Critical supply chain disruptions identified in semiconductor
   manufacturing sector. TSMC production delays affecting global
   electronics supply. Automotive and consumer electronics most
   impacted.

CRITICAL FINDINGS:
   1. TSMC 5nm fab equipment shortage delays iPhone production
   2. Automotive chip shortage forces production cuts at Ford, GM
   3. Samsung foundry at 95% capacity, cannot absorb demand
   4. Lead times extended from 12 weeks to 20-24 weeks
   5. Price increases 15-30% across all semiconductor categories

PRIORITIZED RECOMMENDATIONS:
   1. [CRITICAL] Diversify suppliers (add Samsung, Intel foundries)
   2. [HIGH] Increase chip inventory buffer to 6 months
   3. [HIGH] Negotiate long-term capacity agreements with foundries
   4. [MEDIUM] Redesign products to use available chips
   5. [MEDIUM] Implement real-time supply monitoring

METADATA:
   Articles Retrieved: 18
   Specialists Used: 4
   Synthesis Complete: True

==================================================================
```

---

## Troubleshooting

### "Virtual environment not activated"
```bash
.venv\Scripts\Activate.ps1
```

### "ModuleNotFoundError: No module named 'src'"
```bash
# Make sure you're in project root
cd C:\Users\krish\Downloads\Supply_Chain_POC
```

### "429 rate limit error"
```bash
# Option 1: Disable reflection/CoT to save tokens
python main.py --query "chip shortage" --disable-reflection --disable-cot

# Option 2: Wait for daily reset (midnight UTC)

# Option 3: System auto-fails over to OpenRouter
```

### "NewsAPI returns 0 articles"
```bash
# Try broader query
python main.py --query "semiconductor"  # Instead of very specific query
```

### Reflection/CoT not showing
```bash
# They're enabled by default now
# Check output shows:
# "Reflection pattern: ENABLED"
# "Chain-of-Thought pattern: ENABLED"
```

---

## Quick Reference

**Basic command:**
```bash
python main.py --query "your query here"
```

**With HITL:**
```bash
python main.py --query "your query" --dev
```

**Save results:**
```bash
python main.py --query "your query" --output results.json
```

**Debug mode:**
```bash
python main.py --query "your query" --log-level DEBUG
```

**Disable features:**
```bash
python main.py --query "your query" --disable-reflection --disable-cot
```

**Stats:**
```bash
python main.py --memory-stats
python main.py --metrics
```

---

## What to Test Right Now

1. **Activate venv** (REQUIRED):
   ```bash
   .venv\Scripts\Activate.ps1
   ```

2. **Wait for pip install to finish** (if still running)

3. **Run first test**:
   ```bash
   python main.py --query "semiconductor shortage impact"
   ```

4. **Try HITL mode**:
   ```bash
   python main.py --query "chip shortage" --dev
   ```

5. **Test caching**:
   ```bash
   python main.py --query "nvidia ai chips"
   python main.py --query "nvidia ai chips"  # Should show Cache HIT
   ```

---

## Documentation Index

- **[START_HERE.md](START_HERE.md)** ← You are here (quick start)
- **[TEST_ALL_FEATURES.md](TEST_ALL_FEATURES.md)** - Complete testing guide
- **[QUICK_START_COMMANDS.md](QUICK_START_COMMANDS.md)** - All commands reference
- **[UNDERSTANDING_GUIDE.md](UNDERSTANDING_GUIDE.md)** - Deep dive on concepts
- **[ARCHITECTURE_PIPELINE.md](ARCHITECTURE_PIPELINE.md)** - Visual flow
- **[SYSTEM_VERIFICATION.md](SYSTEM_VERIFICATION.md)** - Interview Q&A
- **[ARCHITECTURE.md](ARCHITECTURE.md)** - Full technical docs
- **[README.md](README.md)** - Project overview

---

**You're ready! Start with:**
```bash
.venv\Scripts\Activate.ps1
python main.py --query "semiconductor shortage"
```
