# Complete Feature Testing Guide

## Current Status

### ✅ ENABLED Features
- Multi-agent system (4 specialists)
- Reflection pattern (ENABLED by default)
- Chain-of-Thought (ENABLED by default)
- NewsAPI caching (10-minute cache)
- Human-in-the-loop (--dev flag)
- Rate limiting (Groq + OpenRouter)
- Guardrails with retry logic
- Memory system
- Metrics tracking

### ⚠️ What's NOT Implemented
- Vector DB (uses keyword indexing instead)

---

## Prerequisites

### 1. Virtual Environment - ACTIVATE IT

```bash
# Windows PowerShell:
.venv\Scripts\Activate.ps1

# Windows Command Prompt:
.venv\Scripts\activate.bat

# Verify activation (should show (.venv) in prompt):
# (.venv) C:\Users\krish\Downloads\Supply_Chain_POC>
```

### 2. API Keys - CONFIGURED ✅

Your .env file has:
- NEWSAPI_KEY ✅
- GROQ_API_KEY ✅
- OPENROUTER_API_KEY ✅

---

## Test Commands (Copy-Paste Ready)

### Test 1: Basic Multi-Agent Analysis

**Command:**
```bash
python main.py --query "semiconductor shortage impact on automotive industry"
```

**What this tests:**
- Multi-agent system (4 specialists if high severity)
- Tool usage (NewsAPI + risk categorization)
- Supervisor routing
- Reflection pattern (ENABLED)
- Chain-of-Thought (ENABLED)
- Synthesis

**Expected output:**
```
╔══════════════════════════════════════════════════════════════╗
║     Supply Chain Risk Assessment - Multi-Agent System        ║
║              Powered by LangGraph & Groq LLMs                ║
╚══════════════════════════════════════════════════════════════╝

Analyzing: semiconductor shortage impact on automotive industry
Reflection pattern: ENABLED
Chain-of-Thought pattern: ENABLED

Running workflow...

[News retrieval logs...]
[Risk categorization logs...]
[Supervisor logs...]
[Specialist logs...]
[Synthesis logs...]

==================================================================
ANALYSIS COMPLETE
==================================================================

OVERALL RISK LEVEL: HIGH

EXECUTIVE SUMMARY:
   [Detailed analysis here]

CRITICAL FINDINGS:
   1. TSMC 5nm fab delay impacts chip supply
   2. Automotive production delays expected
   ...

PRIORITIZED RECOMMENDATIONS:
   1. [HIGH] Diversify semiconductor suppliers
   2. [MEDIUM] Increase chip inventory buffer
   ...

METADATA:
   Articles Retrieved: 18
   Specialists Used: 4
   Synthesis Complete: True

==================================================================
```

---

### Test 2: Human-in-the-Loop (HITL) Mode

**Command:**
```bash
python main.py --query "port congestion Los Angeles" --dev
```

**What this tests:**
- HITL interrupts before each specialist
- Manual approval workflow
- State inspection

**Expected interaction:**
```
Analyzing: port congestion Los Angeles
Development mode: Human-in-the-loop enabled
Reflection pattern: ENABLED
Chain-of-Thought pattern: ENABLED

Running workflow...

[After news retrieval and categorization...]

=== INTERRUPT at logistics_specialist ===

About to execute: logistics_specialist
Current state summary: 18 articles, 0 specialist reports

Proceed? (y/n/skip): y

[Logistics specialist runs...]

=== INTERRUPT at manufacturing_specialist ===

About to execute: manufacturing_specialist
Current state summary: 18 articles, 1 specialist reports

Proceed? (y/n/skip): y

[Continue for all specialists...]

=== INTERRUPT at synthesis ===

About to execute: synthesis
Current state summary: 18 articles, 4 specialist reports

Proceed? (y/n/skip): y

[Synthesis runs and completes...]
```

**What to try:**
- Press `y` to proceed normally
- Press `skip` to skip a specialist
- Press `n` to abort workflow

---

### Test 3: NewsAPI Caching Test

**Command:**
```bash
# Run same query twice within 10 minutes
python main.py --query "chip shortage"
python main.py --query "chip shortage"
```

**What this tests:**
- First call: Fresh API call (counts against 100/day limit)
- Second call: Cache HIT (does NOT count against limit)

**Expected output (second run):**
```
INFO - Cache HIT for query: chip shortage AND (supply chain OR logistics OR manufacturing) (saved API call)
INFO - Returning cached result (age: 0:00:15) for query: chip shortage
```

**Cache expires after 10 minutes** - third call after 10 min will be fresh API call.

---

### Test 4: Different Query Examples (User Queries)

**All of these require user-specific queries:**

```bash
# Example 1: Chinese semiconductor industry
python main.py --query "chinese semiconductor industry export ban"

# Example 2: NVIDIA AI chips
python main.py --query "nvidia ai chips supply chain"

# Example 3: Tesla factory
python main.py --query "tesla gigafactory production issues"

# Example 4: Global shipping
python main.py --query "global shipping container shortage"

# Example 5: Ransomware attack
python main.py --query "manufacturing ransomware attack supply chain"

# Example 6: Port strike
python main.py --query "port workers strike logistics impact"
```

**Each query will:**
1. Fetch relevant news from NewsAPI
2. Categorize risks
3. Route to appropriate specialists based on severity
4. Use reflection to improve analysis
5. Use chain-of-thought for synthesis

---

### Test 5: Save Results to File

**Command:**
```bash
python main.py --query "factory fire semiconductor Taiwan" --output results.json
```

**What this tests:**
- Full analysis saved to JSON file
- Can review detailed specialist reports
- Includes metadata, validation flags, timing

**Expected output:**
```
[Normal analysis output...]

Full results saved to: results.json
```

**Check results.json:**
```bash
notepad results.json
```

**Contents:**
```json
{
  "query": "factory fire semiconductor Taiwan",
  "news_articles": [...],
  "risk_categories": {...},
  "specialist_reports": {
    "logistics": {...},
    "manufacturing": {...}
  },
  "final_analysis": {...},
  "metadata": {
    "articles_count": 18,
    "specialists_used": ["logistics", "manufacturing"],
    "reflection_enabled": true,
    "cot_enabled": true
  }
}
```

---

### Test 6: View Memory Statistics

**Command:**
```bash
python main.py --memory-stats
```

**What this tests:**
- Memory system storing past queries
- Short-term memory (last 10 queries)

**Expected output:**
```json
{
  "total_queries": 5,
  "recent_queries": 5,
  "long_term_patterns": 2
}

Recent Queries: 5
```

---

### Test 7: View Metrics Dashboard

**Command:**
```bash
python main.py --metrics
```

**What this tests:**
- Business metrics (risk identification rate, response time)
- Technical metrics (article precision, specialist success rate)

**Expected output:**
```json
{
  "business_metrics": {
    "total_queries": 5,
    "avg_response_time": 24.3,
    "risk_identification_rate": 0.96
  },
  "technical_metrics": {
    "article_precision": 0.92,
    "specialist_success_rate": 0.95,
    "llm_format_compliance": 0.96
  }
}
```

---

### Test 8: Debug Mode (Verbose Logging)

**Command:**
```bash
python main.py --query "chip shortage" --log-level DEBUG
```

**What this tests:**
- Detailed logging of every step
- LLM call tracking
- Token usage
- Validation results
- Cache hits/misses

**Expected output (verbose):**
```
DEBUG - Fetching articles from NewsAPI for query: chip shortage
DEBUG - Cache MISS for query: chip shortage AND (supply chain OR logistics OR manufacturing)
DEBUG - Retrieved 18 articles from NewsAPI
DEBUG - Stored 18 articles in cache
DEBUG - Categorizing risks (rule-based)
DEBUG - Categories: {'manufacturing': 12, 'logistics': 6}
DEBUG - Supervisor evaluating severity
DEBUG - LLM call: supervisor, model: llama-3.1-8b-instant
DEBUG - Rate limiter: spacing requests (2.0s since last)
DEBUG - Groq usage: 15/1000 daily requests for 70B model
DEBUG - Supervisor output: severity=high, specialists=[manufacturing, logistics]
DEBUG - Running manufacturing specialist
DEBUG - LLM call: manufacturing_specialist, model: llama-3.3-70b-versatile
DEBUG - Validation passed: manufacturing_specialist
DEBUG - Running logistics specialist
DEBUG - LLM call: logistics_specialist, model: llama-3.3-70b-versatile
DEBUG - Validation FAILED: logistics_specialist (missing recommendations)
DEBUG - Retrying with stricter prompt (attempt 2/3)
DEBUG - Validation passed: logistics_specialist
DEBUG - Reflection pattern: analyzing initial outputs
DEBUG - Chain-of-thought: synthesis step-by-step reasoning
DEBUG - Final analysis complete
```

---

### Test 9: Disable Reflection/CoT (To Save Tokens)

**Commands:**
```bash
# Disable both (fastest, cheapest)
python main.py --query "chip shortage" --disable-reflection --disable-cot

# Disable only reflection
python main.py --query "chip shortage" --disable-reflection

# Disable only CoT
python main.py --query "chip shortage" --disable-cot
```

**What this tests:**
- Ability to toggle features via CLI
- Token savings (2-3x faster without reflection/CoT)

**Expected output:**
```
Analyzing: chip shortage
Reflection pattern: DISABLED
Chain-of-Thought pattern: DISABLED
```

---

### Test 10: Test Rate Limiting (Run Multiple Queries)

**Commands:**
```bash
# Run 5 queries rapidly to test rate limiter
python main.py --query "query 1"
python main.py --query "query 2"
python main.py --query "query 3"
python main.py --query "query 4"
python main.py --query "query 5"
```

**What this tests:**
- Request spacing (2 seconds between LLM calls)
- Daily budget tracking
- No 429 errors

**Expected in logs:**
```
INFO - Rate limiter: spacing requests (waiting 2.0s)
INFO - Groq usage: 25/1000 daily requests (70B model)
INFO - Groq usage: 145/14400 daily requests (8B model)
```

---

## Feature Status Summary

| Feature | Status | How to Test | Expected Behavior |
|---------|--------|-------------|-------------------|
| **Multi-Agent** | ✅ Enabled | Any query | 2-4 specialists run based on severity |
| **Reflection** | ✅ Enabled by default | Any query | Critiques and improves analysis |
| **Chain-of-Thought** | ✅ Enabled by default | Any query | Step-by-step reasoning in synthesis |
| **NewsAPI Caching** | ✅ Implemented | Run same query 2x | Second call uses cache (logs "Cache HIT") |
| **HITL** | ✅ Available | Use `--dev` flag | Prompts before each specialist |
| **Tool Usage** | ✅ Working | Check logs | NewsAPI call, risk categorization |
| **Supervisor** | ✅ Working | Different severity queries | Routes to 0-4 specialists |
| **Guardrails** | ✅ Working | DEBUG logs | Shows validation pass/fail, retries |
| **Rate Limiting** | ✅ Working | Multiple queries | Request spacing, no 429 errors |
| **Memory** | ✅ Working | `--memory-stats` | Stores past queries |
| **Metrics** | ✅ Working | `--metrics` | Shows performance stats |
| **Prompt Engineering** | ✅ Implemented | Any query | Structured JSON prompts |

---

## Understanding HITL Workflow

**Code location:** [src/graph/workflow.py:76-83](../src/graph/workflow.py#L76-L83)

**Interrupts happen BEFORE these nodes:**
1. logistics_specialist
2. manufacturing_specialist
3. compliance_specialist
4. cybersecurity_specialist
5. synthesis

**Example interaction:**
```bash
$ python main.py --query "chip shortage" --dev

About to execute: logistics_specialist
Current state summary: 18 articles, 0 specialist reports

Proceed? (y/n/skip): y        # ← You type 'y'
[Logistics runs...]

About to execute: manufacturing_specialist
Current state summary: 18 articles, 1 specialist reports

Proceed? (y/n/skip): skip     # ← You type 'skip' to save tokens
[Manufacturing skipped...]

About to execute: synthesis
Current state summary: 18 articles, 1 specialist reports

Proceed? (y/n/skip): y        # ← You type 'y'
[Synthesis runs with only 1 specialist report...]
```

**When to use HITL:**
- Testing prompts (see what articles each specialist gets)
- Debugging failures (which specialist is causing errors?)
- Controlling costs (skip low-priority specialists to save tokens)
- Learning workflow (understand what each node does)

---

## Verification Checklist

Run these commands in order to verify everything works:

```bash
# 1. Activate virtual environment
.venv\Scripts\Activate.ps1

# 2. Basic test (with reflection + CoT enabled)
python main.py --query "semiconductor shortage"

# 3. Test caching (run same query twice)
python main.py --query "chip shortage"
python main.py --query "chip shortage"

# 4. Test HITL mode
python main.py --query "port strike" --dev

# 5. Test different user queries
python main.py --query "nvidia ai chips supply chain"
python main.py --query "chinese semiconductor export ban"

# 6. Test saving to file
python main.py --query "tesla factory fire" --output results.json

# 7. Check memory
python main.py --memory-stats

# 8. Check metrics
python main.py --metrics

# 9. Debug mode
python main.py --query "factory fire" --log-level DEBUG

# 10. Disable features to save tokens
python main.py --query "chip shortage" --disable-reflection --disable-cot
```

---

## Understanding Cache Behavior

**NewsAPI caching is ALREADY implemented:**

**Cache duration:** 10 minutes

**How it works:**
```
Query 1: "chip shortage" at 10:00 AM
→ Cache MISS (fresh API call)
→ Stores in cache with timestamp

Query 2: "chip shortage" at 10:05 AM (5 minutes later)
→ Cache HIT (returns cached data)
→ NO API call (saves 1 of your 100 daily requests)

Query 3: "chip shortage" at 10:15 AM (15 minutes later)
→ Cache EXPIRED (makes fresh API call)
→ Stores new data in cache
```

**Cache statistics:**
```bash
# Check cache stats (requires adding this to main.py)
python -c "from src.tools.news_retrieval import NewsRetrievalTool; print(NewsRetrievalTool.get_cache_stats())"
```

**Output:**
```json
{
  "total_cache_entries": 3,
  "total_cached_articles": 54,
  "cache_duration_minutes": 10,
  "oldest_entry_age_seconds": 287,
  "newest_entry_age_seconds": 12,
  "queries_cached": [
    "chip shortage AND (supply chain OR logistics OR manufacturing)",
    "nvidia ai chips AND (supply chain OR logistics OR manufacturing)",
    "port strike AND (supply chain OR logistics OR manufacturing)"
  ]
}
```

---

## Common Issues & Solutions

### Issue 1: "Virtual environment not activated"
```
Solution: .venv\Scripts\Activate.ps1
```

### Issue 2: "ModuleNotFoundError: No module named 'src'"
```
Solution: Make sure you're in the project root directory
cd C:\Users\krish\Downloads\Supply_Chain_POC
```

### Issue 3: "429 rate limit error from Groq"
```
Solution: You've hit daily limit (1000 for 70B model)
- Wait until midnight UTC
- Or use --disable-reflection --disable-cot to save tokens
- Or switch to OpenRouter (automatic failover)
```

### Issue 4: "NewsAPI returns 0 articles"
```
Possible causes:
- Query too specific (try broader terms)
- No recent news about topic
- NewsAPI daily limit (100 requests) exceeded

Solution: Try different query or check NewsAPI dashboard
```

### Issue 5: "HITL not working"
```
Solution: Must use --dev flag
python main.py --query "your query" --dev
```

---

## Next Steps

1. **Run basic test:**
   ```bash
   python main.py --query "semiconductor shortage"
   ```

2. **Watch the output** - You should see:
   - Reflection pattern: ENABLED
   - Chain-of-Thought pattern: ENABLED
   - Multiple specialists running
   - Final synthesis

3. **Try HITL mode:**
   ```bash
   python main.py --query "chip shortage" --dev
   ```
   - Press 'y' at each prompt to proceed

4. **Test caching:**
   - Run same query twice
   - Second time should show "Cache HIT"

5. **Experiment with different queries:**
   - "nvidia ai chips"
   - "chinese semiconductor"
   - "tesla factory fire"

**You're ready to test all features!**
