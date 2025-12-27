# Quick Start Commands - Supply Chain Risk Assessment

## What's Actually Implemented vs Documentation

### Actually Implemented and Working

1. **Multi-Agent System** - 4 specialist agents (Logistics, Manufacturing, Compliance, Cybersecurity)
2. **Supervisor Pattern** - Routes based on severity
3. **Tool Usage** - News retrieval, risk categorization
4. **Guardrails** - Validation with retry logic
5. **Rate Limiting** - Smart rate limiter for Groq/OpenRouter
6. **Human-in-the-Loop** - Development mode with interrupts
7. **Memory System** - Short-term and long-term storage
8. **Metrics Tracking** - Business and technical metrics

### Partially Implemented (Code Exists But Disabled By Default)

1. **Reflection Pattern** - Code exists but disabled (enable_reflection=False)
2. **Chain-of-Thought** - Code exists but disabled (enable_cot=False)

**Why disabled?** To save tokens on free tier. You can enable them, but they'll use 2-3x more tokens.

### What's NOT Implemented

1. **NewsAPI Rate Limit Caching** - Currently makes fresh API calls every time
2. **Vector DB** - Uses simple keyword indexing for memory

---

## Setup Instructions

### Step 1: Check Virtual Environment

```bash
# Check if venv exists
ls .venv

# If it exists, activate it:
# Windows PowerShell:
.venv\Scripts\Activate.ps1

# Windows Command Prompt:
.venv\Scripts\activate.bat

# Linux/Mac:
source .venv/bin/activate

# Verify activation (should show (.venv) in prompt):
# (.venv) C:\Users\krish\Downloads\Supply_Chain_POC>
```

**Virtual Environment Status:** EXISTS (created on Dec 26)

### Step 2: Install Dependencies (if not done)

```bash
pip install -r requirements.txt
```

### Step 3: Configure API Keys

The .env file has been created. Now edit it with your actual keys:

```bash
# Edit .env file with notepad
notepad .env

# Or any text editor:
code .env  # VS Code
```

**Replace these placeholders:**
```
NEWSAPI_KEY=your_actual_newsapi_key_here
GROQ_API_KEY=your_actual_groq_key_here
OPENROUTER_API_KEY=your_actual_openrouter_key_here
```

**Get API keys from:**
- NewsAPI: https://newsapi.org/register
- Groq: https://console.groq.com/keys
- OpenRouter: https://openrouter.ai/keys (optional)

---

## All Available Commands

### 1. Basic Multi-Agent Analysis (Default Mode)

Tests: Multi-agent system, tool usage, supervisor routing

```bash
python main.py --query "semiconductor shortage impact on automotive industry"
```

**What this does:**
- Fetches news from NewsAPI (tool usage)
- Categorizes risks (rule-based tool)
- Supervisor evaluates severity
- Routes to specialists based on severity
- 4 specialists analyze in parallel (if high severity)
- Synthesis combines reports

**Output:**
```
ANALYSIS COMPLETE
OVERALL RISK LEVEL: HIGH
EXECUTIVE SUMMARY: [Summary here]
CRITICAL FINDINGS:
  1. TSMC 5nm fab delay impacts chip supply
  2. Automotive production delays expected
PRIORITIZED RECOMMENDATIONS:
  1. [HIGH] Diversify semiconductor suppliers
  2. [MEDIUM] Increase chip inventory buffer
```

### 2. Development Mode with Human-in-the-Loop

Tests: HITL interrupts, manual approval

```bash
python main.py --query "port congestion Los Angeles" --dev
```

**What this does:**
- Same as basic mode BUT pauses before each specialist
- You get prompted: "Proceed? (y/n/skip)"
- Can inspect state, skip specialists, or abort

**Output:**
```
About to execute: logistics_specialist
Current state summary: 18 articles, 0 specialist reports

Proceed? (y/n/skip): y

[Logistics Specialist] Running...
[Logistics Specialist] Complete

About to execute: manufacturing_specialist
...
```

**When to use:**
- Testing prompts
- Debugging which specialist is failing
- Controlling token costs (skip low-priority specialists)

### 3. Save Results to File

```bash
python main.py --query "factory fire semiconductor Taiwan" --output results.json
```

**Output:**
- Full JSON result saved to `results.json`
- Includes all specialist reports, metadata, validation flags

### 4. View Memory Statistics

```bash
python main.py --memory-stats
```

**Output:**
```json
{
  "total_queries": 15,
  "recent_queries": 10,
  "long_term_patterns": 5
}
```

### 5. View Metrics Dashboard

```bash
python main.py --metrics
```

**Output:**
```json
{
  "business_metrics": {
    "risk_identification_rate": 0.96,
    "avg_response_time": 15.3
  },
  "technical_metrics": {
    "article_precision": 0.92,
    "specialist_success_rate": 0.95
  }
}
```

### 6. Debug Mode (Verbose Logging)

```bash
python main.py --query "chip shortage" --log-level DEBUG
```

**Output:**
- Detailed logs in console
- Shows every LLM call, token count, validation result
- Useful for debugging

### 7. Enable Reflection Pattern (Experimental)

**NOT in main.py by default.** To enable, edit `main.py` line 196:

```python
# Change from:
enable_reflection=False

# To:
enable_reflection=True
```

Then run:
```bash
python main.py --query "semiconductor shortage"
```

**Warning:** Uses 2-3x more tokens. Will hit Groq rate limits faster.

### 8. Enable Chain-of-Thought (Experimental)

**NOT in main.py by default.** To enable, edit `main.py` line 197:

```python
# Change from:
enable_cot=False

# To:
enable_cot=True
```

Then run:
```bash
python main.py --query "semiconductor shortage"
```

**Warning:** Uses 2x more tokens.

---

## What is setup.ps1?

**File:** [setup.ps1](c:\Users\krish\Downloads\Supply_Chain_POC\setup.ps1)

**What it does:**
1. Checks if .venv exists (if not, creates it)
2. Activates virtual environment
3. Upgrades pip
4. Installs requirements.txt
5. Reminds you to create .env file

**Is it required?** NO
- It's just a convenience script for Windows users
- You can do all steps manually
- If you've already created .venv and installed deps, you don't need it

**When to use:**
- First-time setup
- After cloning repo on new machine
- If dependencies change

**How to use:**
```powershell
# Windows PowerShell:
.\setup.ps1
```

**If you get "execution policy" error:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
.\setup.ps1
```

---

## Architecture Flow: Where Things Happen

### Complete Pipeline Flow

```
USER COMMAND
python main.py --query "chip shortage"
    |
    v
[main.py]
    |
    +---> Calls run_workflow(query, enable_hitl, enable_reflection, enable_cot)
    |
    v
[src/graph/workflow.py]
    |
    +---> Creates StateGraph (LangGraph)
    +---> Adds all nodes
    +---> Sets up edges
    +---> Compiles workflow
    |
    v
WORKFLOW EXECUTION STARTS
    |
    v
[Node 1: news_retrieval] - src/graph/nodes.py
    |
    +---> Calls NewsAPI (src/tools/news_retrieval.py)
    +---> NO LLM USED (just HTTP request)
    +---> Updates state: news_articles = [18 articles]
    |
    v
[Node 2: risk_categorization] - src/graph/nodes.py
    |
    +---> Rule-based keyword matching (src/tools/risk_categorizer.py)
    +---> NO LLM USED (regex pattern matching)
    +---> Updates state: risk_categories = {manufacturing: 12, logistics: 6}
    |
    v
[Node 3: supervisor] - src/graph/nodes.py
    |
    +---> USES LLM (llama-3.1-8b-instant via src/llm_engine.py)
    +---> Rate limiter called BEFORE LLM (src/utils/rate_limiter.py)
    +---> Evaluates severity, decides routing
    +---> Updates state: severity_level = "high", specialists_needed = ["manufacturing", "logistics"]
    |
    v
[Node 4-7: Specialists] - src/graph/nodes.py (PARALLEL EXECUTION)
    |
    +---> If HITL enabled: INTERRUPT HERE (user prompted)
    |
    +---> [logistics_specialist]
    |     +---> USES LLM (llama-3.3-70b-versatile via src/llm_engine.py)
    |     +---> Rate limiter called BEFORE LLM
    |     +---> Analyzes logistics risks
    |     +---> Guardrails validate output (src/evaluation/output_validator.py)
    |     +---> If validation fails: Retry with stricter prompt (up to 3x)
    |     +---> Updates state: logistics_report = {...}
    |
    +---> [manufacturing_specialist]
    |     +---> USES LLM (llama-3.3-70b-versatile)
    |     +---> Same pattern as logistics
    |     +---> Updates state: manufacturing_report = {...}
    |
    +---> [compliance_specialist]
    |     +---> USES LLM (llama-3.3-70b-versatile)
    |     +---> Same pattern
    |     +---> Updates state: compliance_report = {...}
    |
    +---> [cybersecurity_specialist]
          +---> USES LLM (llama-3.3-70b-versatile)
          +---> Same pattern
          +---> Updates state: cybersecurity_report = {...}
    |
    | ALL 4 SPECIALISTS RUN IN PARALLEL
    | LangGraph waits for all to complete
    |
    v
[Node 8: synthesis] - src/graph/nodes.py
    |
    +---> If HITL enabled: INTERRUPT HERE (user prompted)
    |
    +---> USES LLM (llama-3.3-70b-versatile via src/llm_engine.py)
    +---> Rate limiter called BEFORE LLM
    +---> Combines all specialist reports
    +---> Chain-of-Thought used here (if enable_cot=True)
    +---> Ranks risks, generates recommendations
    +---> Updates state: final_analysis = {...}
    |
    v
[Memory System] - src/memory/memory_system.py
    |
    +---> Stores query and result
    +---> NO LLM USED (code logic)
    |
    v
[Metrics Tracker] - src/metrics/tracker.py
    |
    +---> Records analysis metrics
    +---> NO LLM USED (code logic)
    |
    v
[main.py]
    |
    +---> Prints formatted summary
    +---> Saves to file (if --output specified)
    |
    v
DONE
```

### Where LLMs Are Used

| Module | LLM Used? | Location in Code | When Called |
|--------|-----------|------------------|-------------|
| News Retrieval | NO | src/tools/news_retrieval.py | news_retrieval_node |
| Risk Categorization | NO | src/tools/risk_categorizer.py | risk_categorization_node |
| Supervisor | YES | src/graph/nodes.py → LLMEngine | supervisor_node |
| Specialists (4x) | YES | src/graph/nodes.py → LLMEngine | specialist nodes |
| Synthesis | YES | src/graph/nodes.py → LLMEngine | synthesis_node |
| Reflection | YES* | src/agents/reflection_agent.py | Only if enabled |
| Chain-of-Thought | YES* | src/agents/cot_agent.py | Only if enabled |
| Guardrails | NO | src/evaluation/output_validator.py | After each LLM call |
| Rate Limiter | NO | src/utils/rate_limiter.py | Before each LLM call |

*Currently disabled by default

### Where HITL Interrupts Happen

**Code:** [src/graph/workflow.py:76-83](c:\Users\krish\Downloads\Supply_Chain_POC\src\graph\workflow.py#L76-L83)

```python
if enable_hitl:
    workflow.interrupt_before("logistics_specialist")      # Interrupt 1
    workflow.interrupt_before("manufacturing_specialist")  # Interrupt 2
    workflow.interrupt_before("compliance_specialist")     # Interrupt 3
    workflow.interrupt_before("cybersecurity_specialist")  # Interrupt 4
    workflow.interrupt_before("synthesis")                 # Interrupt 5
```

**When you run with --dev flag:**
- System pauses BEFORE each specialist
- You see: "About to execute: logistics_specialist"
- You choose: Proceed (y), Abort (n), or Skip (skip)
- If you proceed, specialist runs
- After all specialists, pauses BEFORE synthesis

**Why interrupt BEFORE, not AFTER:**
- You can prevent expensive LLM calls
- You can inspect what articles will be sent
- You can skip specialists to save tokens

---

## Testing Each Feature

### Test 1: Multi-Agent System

```bash
python main.py --query "Tesla Gigafactory fire impact"
```

**What to look for in output:**
- "Specialists Used: 2" or "Specialists Used: 4" (depends on severity)
- Separate sections for each specialist (Logistics, Manufacturing, etc.)
- Final synthesis combining all reports

### Test 2: Tool Usage (NewsAPI + Risk Categorization)

```bash
python main.py --query "port strike" --log-level DEBUG
```

**What to look for in logs:**
```
DEBUG - Fetching news from NewsAPI for query: port strike
DEBUG - Retrieved 18 articles
DEBUG - Categorizing risks (rule-based)
DEBUG - Categories: {'logistics': ['port strike...'], 'compliance': [...]}
```

### Test 3: Supervisor Routing

Try different severities:

```bash
# High severity (should route to all 4 specialists)
python main.py --query "global semiconductor shortage crisis"

# Medium severity (should route to 2-3 specialists)
python main.py --query "minor port delay Singapore"

# Low severity (should skip specialists)
python main.py --query "company earnings report"
```

**What to look for:**
- High: "Specialists Used: 4"
- Medium: "Specialists Used: 2"
- Low: "Specialists Used: 0" (straight to synthesis)

### Test 4: Human-in-the-Loop

```bash
python main.py --query "chip shortage" --dev
```

**What to do:**
1. When prompted "Proceed? (y/n/skip)", press 'y' to continue
2. Try pressing 'skip' to skip a specialist
3. Try pressing 'n' to abort

### Test 5: Guardrails and Validation

```bash
python main.py --query "factory fire" --log-level DEBUG
```

**What to look for in logs:**
```
DEBUG - Validation passed: logistics_specialist
DEBUG - Validation FAILED: manufacturing_specialist (missing field: recommendations)
DEBUG - Retrying with stricter prompt (attempt 2/3)
DEBUG - Validation passed: manufacturing_specialist
```

### Test 6: Rate Limiting

```bash
# Run multiple queries rapidly
python main.py --query "query 1"
python main.py --query "query 2"
python main.py --query "query 3"
```

**What to look for in logs:**
```
INFO - Rate limiter: Spacing requests (waiting 2 seconds)
INFO - Groq usage: 15/1000 daily requests
```

### Test 7: Memory System

```bash
# Run a few queries
python main.py --query "chip shortage"
python main.py --query "port congestion"

# Then check memory
python main.py --memory-stats
```

**Output:**
```json
{
  "total_queries": 2,
  "recent_queries": 2
}
```

### Test 8: Metrics

```bash
# Run a few queries
python main.py --query "factory fire"

# Then check metrics
python main.py --metrics
```

**Output:**
```json
{
  "business_metrics": {
    "total_queries": 1,
    "avg_response_time": 15.3
  }
}
```

---

## Summary: What You Can Test RIGHT NOW

| Feature | Command | What to Observe |
|---------|---------|----------------|
| Multi-Agent | `python main.py --query "chip shortage"` | Multiple specialists in output |
| Tool Usage | Same (check logs) | NewsAPI call, risk categorization |
| Supervisor | Try different queries (high/med/low severity) | Different specialist counts |
| HITL | Add `--dev` flag | Prompts for approval |
| Guardrails | Check DEBUG logs | Validation pass/fail, retries |
| Rate Limiting | Run multiple queries | Request spacing in logs |
| Memory | `python main.py --memory-stats` | Stored queries count |
| Metrics | `python main.py --metrics` | Performance statistics |
| Reflection | Edit main.py, enable | 2-3x token usage |
| Chain-of-Thought | Edit main.py, enable | Step-by-step reasoning |

---

## Common Issues

**Issue: "NEWSAPI_KEY not found"**
```
Solution: Edit .env file with your actual NewsAPI key
```

**Issue: "Virtual environment not activated"**
```
Solution: .venv\Scripts\Activate.ps1 (Windows PowerShell)
```

**Issue: "ModuleNotFoundError: No module named 'src'"**
```
Solution: Run from project root (Supply_Chain_POC/)
```

**Issue: "429 rate limit error"**
```
Solution: You've hit Groq daily limit. Wait until midnight UTC or use OpenRouter
```

**Issue: "Reflection/CoT not running"**
```
Solution: They're disabled by default. Edit main.py lines 196-197 to enable
```

---

## Next Steps

1. **Edit .env** - Add your API keys
2. **Test basic command** - `python main.py --query "chip shortage"`
3. **Try HITL mode** - `python main.py --query "port strike" --dev`
4. **Check logs** - Look for validation, rate limiting, specialist calls
5. **Experiment** - Try different queries, enable/disable features

**You're ready to test the system!**
