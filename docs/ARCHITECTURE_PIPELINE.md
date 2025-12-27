# Architecture Pipeline - Visual Flow

## Simple Pipeline View

```
USER QUERY
    |
    | "Analyze semiconductor shortage risks"
    |
    v
+-----------------------------------+
|   MODULE 1: NEWS RETRIEVAL        |
|   Tool (NewsAPI)                  |
|   --------------------------------|
|   Input: Search query             |
|   Output: 20 articles             |
|   Why: LLMs can't fetch real data |
|   Model: None (API call)          |
|   Success: 90% relevant articles  |
+-----------------------------------+
    |
    | 20 articles about chips
    |
    v
+-----------------------------------+
|   MODULE 2: RISK CATEGORIZATION   |
|   Rule-Based (Keywords)           |
|   --------------------------------|
|   Input: 20 articles              |
|   Output: Categories + Severity   |
|   Why: Cheaper than LLM           |
|   Model: None (regex matching)    |
|   Success: 85% accuracy           |
+-----------------------------------+
    |
    | Manufacturing: 12 articles
    | Logistics: 6 articles
    | Severity: HIGH
    |
    v
+-----------------------------------+
|   MODULE 3: SUPERVISOR            |
|   LLM Agent (Orchestrator)        |
|   --------------------------------|
|   Input: Categories + Severity    |
|   Output: Routing decision        |
|   Why: Controlled dynamic routing |
|   Model: llama-3.1-8b-instant     |
|   Success: Correct routing 95%    |
+-----------------------------------+
    |
    | Decision: HIGH severity
    | Route to: Manufacturing + Logistics
    |
    v
+-----------------------------------+
|   MODULE 4: CONTEXT MANAGER       |
|   Context Pruning                 |
|   --------------------------------|
|   Input: 18 articles (12+6)       |
|   Output: Top 3 per specialist    |
|   Why: LLMs degrade above 4K tok  |
|   Model: None (filtering logic)   |
|   Success: 77% token reduction    |
+-----------------------------------+
    |
    | Manufacturing: 3 articles (4K tokens)
    | Logistics: 3 articles (4K tokens)
    |
    +------------------+------------------+
    |                                     |
    v                                     v
+-------------------+         +-------------------+
|   MODULE 5a:      |         |   MODULE 5b:      |
|   MANUFACTURING   |         |   LOGISTICS       |
|   SPECIALIST      |         |   SPECIALIST      |
|   LLM Agent       |         |   LLM Agent       |
|   ----------------|         |   ----------------|
|   Input: 3 arts   |         |   Input: 3 arts   |
|   Output: Report  |         |   Output: Report  |
|   Why: Domain exp |         |   Why: Domain exp |
|   Model: 70b      |         |   Model: 70b      |
|   Success: 90%    |         |   Success: 90%    |
+-------------------+         +-------------------+
    |                                     |
    | Manufacturing Report:               | Logistics Report:
    | - Chip fab delays                   | - Shipping delays
    | - Impact: 8/10                      | - Impact: 6/10
    | - Rec: Diversify suppliers          | - Rec: Air freight
    |                                     |
    +------------------+------------------+
                       |
                       v
            +-----------------------------------+
            |   MODULE 6: GUARDRAILS            |
            |   Output Validation               |
            |   --------------------------------|
            |   Input: 2 specialist reports     |
            |   Output: Validated reports       |
            |   Why: Catch malformed LLM output |
            |   Model: None (validation logic)  |
            |   Success: 95% pass on first try  |
            +-----------------------------------+
                       |
                       | Valid JSON, all fields present
                       |
                       v
            +-----------------------------------+
            |   MODULE 7: SYNTHESIS             |
            |   LLM Agent (Combiner)            |
            |   --------------------------------|
            |   Input: 2 validated reports      |
            |   Output: Executive summary       |
            |   Why: Translate tech to business |
            |   Model: llama-3.3-70b-versatile  |
            |   Success: Actionable insights    |
            +-----------------------------------+
                       |
                       | Final Report:
                       | - Top 5 risks ranked
                       | - Cross-functional dependencies
                       | - Timeline for mitigation
                       |
                       v
            +-----------------------------------+
            |   MODULE 8: METRICS TRACKING      |
            |   Business + Technical Metrics    |
            |   --------------------------------|
            |   Business: Risk ID rate, time    |
            |   Technical: Token usage, retries |
            |   Why: Debug + stakeholder report |
            |   Model: None (logging)           |
            |   Success: Complete visibility    |
            +-----------------------------------+
                       |
                       v
                  FINAL REPORT
                  Delivered in 24 seconds
```

---

## Supporting Modules (Always Active)

### Module 9: Rate Limiter

```
┌─────────────────────────────────────┐
│   RATE LIMITER (Background)         │
│                                     │
│   ┌─────────────────────────────┐   │
│   │ Request Queue               │   │
│   │ • Space requests every 2s   │   │
│   │ • Track tokens per minute   │   │
│   │ • Monitor daily budget      │   │
│   └─────────────────────────────┘   │
│                                     │
│   ┌─────────────────────────────┐   │
│   │ Groq Status                 │   │
│   │ • 8B: 145/14400 requests    │   │
│   │ • 70B: 23/1000 requests     │   │
│   │ • Tokens: 5200/6000 this min│   │
│   └─────────────────────────────┘   │
│                                     │
│   ┌─────────────────────────────┐   │
│   │ Failover Logic              │   │
│   │ • If Groq exhausted         │   │
│   │ • Switch to OpenRouter      │   │
│   │ • Automatic, no user action │   │
│   └─────────────────────────────┘   │
└─────────────────────────────────────┘
```

**Why it matters:**
Every LLM call goes through rate limiter. Without it: 429 errors, blocked for 60 seconds.

---

### Module 10: LLM Engine (Abstraction Layer)

```
┌─────────────────────────────────────────┐
│   LLM ENGINE                            │
│                                         │
│   ┌───────────────────────────────┐     │
│   │  Agent Request                │     │
│   │  "Analyze logistics risks"    │     │
│   └───────────────────────────────┘     │
│            |                            │
│            v                            │
│   ┌───────────────────────────────┐     │
│   │  Read models.yaml             │     │
│   │  Current: Groq 70B            │     │
│   └───────────────────────────────┘     │
│            |                            │
│            v                            │
│   ┌───────────────────────────────┐     │
│   │  Check Rate Limiter           │     │
│   │  OK to proceed?               │     │
│   └───────────────────────────────┘     │
│            |                            │
│            v                            │
│   ┌───────────────────────────────┐     │
│   │  Make API Call                │     │
│   │  Groq API: llama-3.3-70b      │     │
│   └───────────────────────────────┘     │
│            |                            │
│            +---> Success: Return result │
│            |                            │
│            +---> 429 Error:             │
│                  Retry 3x, then failover│
│                  to OpenRouter          │
│                                         │
│   ┌───────────────────────────────┐     │
│   │  Agent Receives Response      │     │
│   │  (Never knows which provider) │     │
│   └───────────────────────────────┘     │
└─────────────────────────────────────────┘
```

**Why it matters:**
Agents don't create LLM connections. Engine handles provider logic. To swap models: edit YAML, restart. Done.

---

### Module 11: Human-in-the-Loop (Development Mode)

```
DEVELOPMENT MODE (HITL Enabled)
================================

User Query
    |
    v
News Retrieval (automatic)
    |
    v
Risk Categorization (automatic)
    |
    v
Supervisor Decision (automatic)
    |
    | Decision: Route to Manufacturing + Logistics
    |
    v
┌─────────────────────────────────────┐
│   INTERRUPT: Manufacturing Agent    │
│                                     │
│   About to analyze:                 │
│   - Article 1: TSMC delays          │
│   - Article 2: Samsung shortage     │
│   - Article 3: Intel fab issues     │
│                                     │
│   Options:                          │
│   [a] Approve and continue          │
│   [r] Reject and skip this agent    │
│   [e] Edit articles before analysis │
│                                     │
│   Your choice: _                    │
└─────────────────────────────────────┘
    |
    | User presses 'a' (approve)
    |
    v
Manufacturing Specialist (runs)
    |
    v
┌─────────────────────────────────────┐
│   INTERRUPT: Logistics Agent        │
│                                     │
│   About to analyze:                 │
│   - Article 1: Port delays          │
│   - Article 2: Shipping costs up    │
│   - Article 3: Air freight limits   │
│                                     │
│   Options:                          │
│   [a] Approve and continue          │
│   [r] Reject and skip this agent    │
│   [e] Edit articles before analysis │
│                                     │
│   Your choice: _                    │
└─────────────────────────────────────┘
    |
    | User presses 'a' (approve)
    |
    v
Logistics Specialist (runs)
    |
    v
Synthesis (automatic)
    |
    v
Final Report


PRODUCTION MODE (HITL Disabled)
================================

User Query → News → Categorization → Supervisor →
Manufacturing + Logistics (parallel) → Synthesis → Report

No interrupts, runs end-to-end automatically.
```

**Why it matters:**
Development: Catch bad specialist inputs before expensive LLM calls.
Production: Speed (no waiting for human approval).

---

## Decision Points in Pipeline

### Decision 1: Severity-Based Routing

```
Supervisor evaluates severity:

LOW Severity (score 1-3)
    → Skip all specialists
    → Go directly to synthesis
    → Synthesis generates report from news only
    → Why: Not worth specialist token costs

MEDIUM Severity (score 4-6)
    → Route to primary specialists only
    → Logistics + Manufacturing
    → Why: Most supply chain risks are these two domains

HIGH Severity (score 7-10)
    → Route to ALL specialists
    → Logistics + Manufacturing + Compliance + Cybersecurity
    → Why: High-severity needs comprehensive analysis
```

### Decision 2: Provider Failover

```
LLM Engine monitors Groq usage:

Daily Budget OK
    → Use Groq
    → Primary provider

Daily Budget at 90%
    → Log warning
    → Continue with Groq
    → Alert monitoring system

Daily Budget at 100%
    → Automatic failover
    → Switch to OpenRouter
    → Continue seamlessly

OpenRouter also exhausted
    → Return cached results
    → Or wait until midnight reset
    → Notify user of degraded service
```

### Decision 3: Guardrail Retry Logic

```
Specialist returns output:

Attempt 1:
    → Validate format (JSON?)
    → Validate content (all fields present?)
    → If PASS: Continue to synthesis
    → If FAIL: Retry with stricter prompt

Attempt 2:
    → Stricter prompt: "MUST output valid JSON"
    → Validate again
    → If PASS: Continue
    → If FAIL: Retry with even stricter prompt

Attempt 3:
    → Strictest prompt: "Only output JSON, nothing else"
    → Validate again
    → If PASS: Continue
    → If FAIL: Use fallback response

Fallback:
    → Generate safe default output
    → Mark as degraded quality
    → Continue pipeline (don't crash)
```

---

## Parallel vs Sequential Execution

### Parallel: Specialist Agents

```
Supervisor routes to specialists
           |
           +---> Manufacturing Specialist (starts)
           |
           +---> Logistics Specialist (starts)
           |
           +---> Compliance Specialist (starts)
           |
           +---> Cybersecurity Specialist (starts)

All 4 run simultaneously (no dependencies)

Wait for ALL to complete
           |
           v
      Synthesis Agent
```

**Why parallel?**
Specialists analyze same articles independently. No dependency. Sequential would waste time.

**Example timing:**
- Sequential: 4 specialists x 5 seconds each = 20 seconds
- Parallel: max(5, 5, 5, 5) = 5 seconds

---

### Sequential: Main Pipeline

```
News Retrieval
    |
    v (must complete before next)
Risk Categorization
    |
    v (must complete before next)
Supervisor
    |
    v (must complete before next)
Specialists (parallel internally)
    |
    v (must complete before next)
Synthesis
```

**Why sequential?**
Each step depends on previous step's output. Can't categorize risks before fetching news.

---

## Token Flow Analysis

### Example Query: "semiconductor shortage risks"

```
NEWS RETRIEVAL
Input tokens: 50 (API query)
Output tokens: 0 (structured data, not text)
Cost: $0 (NewsAPI, not LLM)

RISK CATEGORIZATION
Input tokens: 0 (rule-based)
Output tokens: 0 (rule-based)
Cost: $0 (keyword matching)

SUPERVISOR
Input tokens: 500 (news summaries)
Output tokens: 100 (routing decision)
Model: llama-3.1-8b-instant (fast)
Cost: $0 (Groq free tier)

CONTEXT MANAGER
Reduces 18 articles (18K tokens) to 6 articles (6K tokens)
Savings: 12K tokens (67% reduction)

MANUFACTURING SPECIALIST
Input tokens: 3000 (3 articles + prompt)
Output tokens: 800 (analysis)
Model: llama-3.3-70b-versatile
Cost: $0 (Groq free tier)

LOGISTICS SPECIALIST
Input tokens: 3000 (3 articles + prompt)
Output tokens: 800 (analysis)
Model: llama-3.3-70b-versatile
Cost: $0 (Groq free tier)

SYNTHESIS
Input tokens: 2000 (2 specialist reports + prompt)
Output tokens: 1200 (executive summary)
Model: llama-3.3-70b-versatile
Cost: $0 (Groq free tier)

TOTAL TOKENS
Input: 8500
Output: 2900
Total: 11,400 tokens
Cost: $0 (free tier)
Time: 24 seconds
```

**Without Context Manager:**
- Input tokens: 20,500 (18K from all articles)
- Would exceed 8K context limit for llama models
- Solution: Context manager prunes to 8.5K input tokens

---

## Error Handling Flow

```
Any LLM Call
    |
    v
Try:
    Rate Limiter Check
        |
        v
    Make API Call
        |
        +---> Success
        |       |
        |       v
        |   Validate Output
        |       |
        |       +---> Valid: Continue
        |       |
        |       +---> Invalid: Retry (3x max)
        |               |
        |               +---> Still invalid: Fallback
        |
        +---> 429 Error
        |       |
        |       v
        |   Exponential Backoff
        |   Retry (3x max)
        |       |
        |       +---> Still failing: Failover to OpenRouter
        |
        +---> Other Error
                |
                v
            Log Error
            Return Degraded Response
            (Don't crash entire pipeline)
```

**Key principle:** Never crash. Always have fallback.

---

## Configuration Changes

### To Swap Models:

```yaml
# Edit config/models.yaml

# Before:
models:
  groq:
    analysis:
      model: llama-3.3-70b-versatile
      temperature: 0.7

# After:
models:
  groq:
    analysis:
      model: mixtral-8x7b-32768  # New model
      temperature: 0.7
```

Restart system. Done. Zero code changes.

---

### To Enable HITL:

```yaml
# Edit config/config.yaml

# Before:
hitl:
  enabled: false

# After:
hitl:
  enabled: true
  interrupt_nodes:
    - logistics_specialist
    - manufacturing_specialist
```

Restart in dev mode. Now pauses before each specialist.

---

### To Adjust Rate Limits:

```yaml
# Edit config/models.yaml

# If Groq changes limits:
rate_limits:
  groq:
    llama-3.3-70b-versatile:
      rpm: 30
      rpd: 1500  # Changed from 1000
      tpm: 12000
      tpd: 150000  # Changed from 100000
```

Rate limiter automatically uses new limits.

---

## Verification Checklist

Interview Preparation:
- [ ] Can explain WHY each module exists (not just what it does)
- [ ] Can trace a query through entire pipeline
- [ ] Can explain decision points (routing, failover, retries)
- [ ] Can justify Groq + OpenRouter (not OpenAI/Anthropic)
- [ ] Can explain LangGraph vs manual orchestration
- [ ] Can describe what happens on errors

Technical Verification:
- [ ] .env file created with API keys
- [ ] models.yaml has only Groq + OpenRouter
- [ ] No emojis in codebase
- [ ] Rate limiter integrated with LLM engine
- [ ] HITL configurable via YAML
- [ ] Context manager limits articles per specialist
- [ ] Guardrails validate each node output
- [ ] Metrics track business + technical separately

---

## Quick Reference: Module Purposes

| Module | Purpose in One Sentence |
|--------|-------------------------|
| News Retrieval | Get current events LLMs can't access |
| Risk Categorization | Filter articles cheaply before LLM analysis |
| Supervisor | Control routing based on severity |
| Context Manager | Keep token usage under limits |
| Specialists | Deep domain analysis (4 experts) |
| Synthesis | Translate technical to business language |
| Guardrails | Catch bad LLM outputs before propagation |
| Rate Limiter | Prevent 429 errors, automatic failover |
| LLM Engine | Swap providers without code changes |
| HITL | Inspect outputs during development |
| Metrics | Debug failures, report to stakeholders |

---

**Remember:** In interviews, explain your THOUGHT PROCESS, not just the solution. "I chose X because Y" is more valuable than "I used X."
