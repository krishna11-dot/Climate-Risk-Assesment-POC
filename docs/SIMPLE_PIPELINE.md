# Simple Pipeline Diagram - One Page Reference

## 🎯 THE COMPLETE FLOW (From Query to Output)

```
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃  USER: "chip shortage impact on automotive industry"        ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛
                            ↓
        ┌───────────────────────────────────────┐
        │ (1) FETCH NEWS FROM NEWSAPI           │
        │ File: src/tools/news_retrieval.py     │
        │ Result: 18 articles                   │
        │ Context Engineering: Max 20 articles  │
        └───────────────────────────────────────┘
                            ↓
        ┌───────────────────────────────────────┐
        │ (2) CATEGORIZE RISKS (Keyword Match)  │
        │ File: src/tools/risk_categorizer.py   │
        │ Keywords: config/risk_categories.py   │
        │ NO LLM - Pure rule-based              │
        │ Result: 3 HIGH, 2 MEDIUM, 0 LOW       │
        └───────────────────────────────────────┘
                            ↓
        ┌───────────────────────────────────────┐
        │ (3) SUPERVISOR ROUTING DECISION       │
        │ File: src/graph/nodes.py:95           │
        │ Rule: 3+ HIGH = ALL specialists       │
        │ Result: ['logistics', 'manufacturing',│
        │          'compliance', 'cybersecurity']│
        └───────────────────────────────────────┘
                            ↓
        ┌───────────────────────────────────────┐
        │ (4) SPECIALISTS RUN IN PARALLEL       │
        └───────────────────────────────────────┘
                            ↓
    ┌────────┬──────────┬──────────┬──────────┐
    │LOGISTIC│MANUFACTU │COMPLIANC │CYBERSECUR│
    │        │RING      │E         │ITY       │
    └────────┴──────────┴──────────┴──────────┘
        ↓        ↓          ↓          ↓
    [PROMPT] [PROMPT]  [PROMPT]  [PROMPT]     ← config/prompts.py
        ↓        ↓          ↓          ↓
    Context Engineering: Each gets top 3 articles
        ↓        ↓          ↓          ↓
    LLM Call LLM Call  LLM Call  LLM Call     ← llm_engine.invoke_with_json()
        ↓        ↓          ↓          ↓
    JSON Out JSON Out  JSON Out  JSON Out     ← Validated & retried if needed
        └────────┴──────────┴──────────┘
                    ↓
        ┌───────────────────────────────────────┐
        │ (5) SYNTHESIS COMBINES ALL REPORTS    │
        │ File: src/graph/nodes.py:292          │
        │ Prompt: config/prompts.py:199         │
        └───────────────────────────────────────┘
                    ↓
    ┌───────────────────────────────────────────┐
    │ OPTIONAL: Chain-of-Thought (6 steps)      │
    │ File: src/agents/cot_agent.py             │
    │ Shows step-by-step reasoning              │
    └───────────────────────────────────────────┘
                    ↓
    ┌───────────────────────────────────────────┐
    │ LLM Call: Synthesize all reports          │
    └───────────────────────────────────────────┘
                    ↓
    ┌───────────────────────────────────────────┐
    │ OPTIONAL: Reflection Pattern              │
    │ File: src/agents/reflection_agent.py      │
    │ Critiques & improves analysis             │
    └───────────────────────────────────────────┘
                    ↓
        ┌───────────────────────────────────────┐
        │ FINAL ANALYSIS (JSON)                 │
        │ • overall_risk_level: "high"          │
        │ • executive_summary: "..."            │
        │ • critical_findings: [...]            │
        │ • prioritized_recommendations: [...]  │
        └───────────────────────────────────────┘
                    ↓
        ┌───────────────────────────────────────┐
        │ FORMATTED OUTPUT (Terminal)           │
        │ File: main.py:29                      │
        │ Shows: Risk level, summary, findings  │
        └───────────────────────────────────────┘
```

---

## 📍 WHERE IS EVERYTHING?

### Core Files Map

| What | Where | Line |
|------|-------|------|
| **Prompts (all 9 prompts)** | [config/prompts.py](config/prompts.py) | Lines 1-360 |
| **Context Engineering** | [src/context/manager.py](src/context/manager.py) | Lines 40-250 |
| **News Retrieval** | [src/tools/news_retrieval.py](src/tools/news_retrieval.py) | Line 42 |
| **Risk Categorization** | [src/tools/risk_categorizer.py](src/tools/risk_categorizer.py) | Lines 42-100 |
| **Risk Keywords** | [config/risk_categories.py](config/risk_categories.py) | Lines 1-50 |
| **Supervisor Node** | [src/graph/nodes.py](src/graph/nodes.py) | Lines 95-140 |
| **Logistics Specialist** | [src/graph/nodes.py](src/graph/nodes.py) | Lines 143-178 |
| **Manufacturing Specialist** | [src/graph/nodes.py](src/graph/nodes.py) | Lines 181-215 |
| **Compliance Specialist** | [src/graph/nodes.py](src/graph/nodes.py) | Lines 218-252 |
| **Cybersecurity Specialist** | [src/graph/nodes.py](src/graph/nodes.py) | Lines 255-289 |
| **Synthesis Node** | [src/graph/nodes.py](src/graph/nodes.py) | Lines 292-401 |
| **Chain-of-Thought Agent** | [src/agents/cot_agent.py](src/agents/cot_agent.py) | Lines 87-240 |
| **Reflection Agent** | [src/agents/reflection_agent.py](src/agents/reflection_agent.py) | Full file |
| **LLM Engine (API calls)** | [src/llm_engine.py](src/llm_engine.py) | Lines 50-150 |
| **Output Formatting** | [main.py](main.py) | Lines 29-121 |

---

## 🔧 CONTEXT ENGINEERING EXPLAINED (3 Points)

### Point #1: Limit News Articles
```python
# src/tools/news_retrieval.py:42
max_articles = 20  # Hard limit

# Why: NewsAPI can return 100+, LLM can't handle all
# Result: 20 articles total
```

### Point #2: Top 3 Articles Per Specialist
```python
# src/context/manager.py:40
MAX_ARTICLES_PER_CONTEXT = 3

def prepare_specialist_context(query, articles, prior_reports):
    # Rank articles by keyword overlap
    relevant_articles = self._select_top_articles(query, articles, 3)
    # Only send top 3 to specialist

# Why: 20 articles = 15k tokens, 3 articles = 1.2k tokens
# Savings: 92% fewer tokens, 92% lower cost
```

### Point #3: Token Counting & Truncation
```python
# src/context/manager.py:169
def count_tokens(text):
    encoding = tiktoken.get_encoding("cl100k_base")
    return len(encoding.encode(text))

def truncate_smart(text, max_tokens=4000):
    if count_tokens(text) > max_tokens:
        # Truncate but keep complete sentences
        return truncated_text

# Why: Prevents exceeding model context window
# Max per node: 4000 tokens
```

---

## 💬 PROMPT STRUCTURE (Every LLM Call)

### Template Format
```
┌─────────────────────────────────────────┐
│ You are a [ROLE] Specialist             │  ← Define role
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│ Analyze the following:                  │  ← Task description
│ Query: {query}                          │  ← Placeholder (filled at runtime)
│ Articles: {articles}                    │  ← Context from ContextManager
│ Focus Areas:                            │
│ - [domain-specific focus]               │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│ Output MUST be valid JSON:              │  ← Format constraint
│ {                                       │
│   "risk_level": "high|medium|low",      │
│   "findings": [...],                    │
│   "recommendations": [...]              │
│ }                                       │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│ CRITICAL: Findings must be SPECIFIC     │  ← Guardrails
└─────────────────────────────────────────┘
```

### How Placeholders Get Filled
```python
# config/prompts.py defines template
LOGISTICS_SPECIALIST_PROMPT = """...[template above]..."""

# src/agents/specialist_agents.py fills placeholders
prompt = LOGISTICS_SPECIALIST_PROMPT.format(
    query="chip shortage impact",        # User input
    articles=curated_context,            # Top 3 articles from ContextManager
    other_insights=str(other_reports)    # Other specialist findings
)

# src/llm_engine.py sends to LLM
result = llm.invoke_with_json(prompt)    # Groq API call
```

---

## 🧠 STATE (The "Whiteboard")

### What Each Node Reads & Writes

```python
State = {
    # Written by Node 1 (News Retrieval)
    'news_articles': [article1, article2, ...],

    # Written by Node 2 (Risk Categorization)
    'categorized_risks': {'supply_issues': [...], 'facility_incident': [...]},
    'risk_summary': {'by_severity': {'high': 3, 'medium': 2, 'low': 0}},

    # Written by Node 3 (Supervisor)
    'specialists_to_invoke': ['logistics', 'manufacturing', 'compliance', 'cybersecurity'],

    # Written by Node 4 (Specialists)
    'specialist_reports': {
        'logistics': {risk_level: 'high', findings: [...], recommendations: [...]},
        'manufacturing': {...},
        'compliance': {...},
        'cybersecurity': {...}
    },

    # Written by Node 5 (Synthesis)
    'final_analysis': {
        'overall_risk_level': 'high',
        'executive_summary': '...',
        'critical_findings': [...],
        'prioritized_recommendations': [...]
    },

    # Optional patterns
    'cot_reasoning': {...},          # Chain-of-Thought steps
    'reflection_critique': {...}     # Reflection improvements
}
```

**Key concept:** Each node reads from state, does its work, writes back to state. LangGraph automatically merges updates.

---

## 🎯 9 LLM CALLS IN YOUR SYSTEM

| LLM Call # | Purpose | Prompt Used | File |
|------------|---------|-------------|------|
| 1 | Logistics analysis | `LOGISTICS_SPECIALIST_PROMPT` | config/prompts.py:28 |
| 2 | Manufacturing analysis | `MANUFACTURING_SPECIALIST_PROMPT` | config/prompts.py:70 |
| 3 | Compliance analysis | `COMPLIANCE_SPECIALIST_PROMPT` | config/prompts.py:113 |
| 4 | Cybersecurity analysis | `CYBERSECURITY_SPECIALIST_PROMPT` | config/prompts.py:156 |
| 5 (optional) | Chain-of-Thought reasoning | `COT_PROMPT` | config/prompts.py:278 |
| 6 | Synthesis (combine reports) | `SYNTHESIS_PROMPT` | config/prompts.py:199 |
| 7 (optional) | Reflection critique | `REFLECTION_PROMPT` | config/prompts.py:244 |
| 8 (optional) | Supervisor routing (not used) | `SUPERVISOR_ROUTING_PROMPT` | config/prompts.py:7 |
| 9 (not used) | LLM Judge evaluation | `LLM_JUDGE_PROMPT` | config/prompts.py:329 |

**Active in typical run:** 6 LLM calls (4 specialists + synthesis + reflection)

**Without reflection/CoT:** 5 LLM calls (4 specialists + synthesis)

**Maximum possible:** 9 LLM calls (all features enabled)

---

## 🔍 DEBUGGING: What Each Flag Shows You

### `--log-level DEBUG`
**Shows:** Every decision, every LLM call, token counts, validation results
```bash
python main.py --query "chip shortage" --log-level DEBUG
```

### `--dev` (Human-in-the-Loop)
**Shows:** Pause before each specialist runs, current state, option to skip
```bash
python main.py --query "chip shortage" --dev
```

### `--output results.json`
**Shows:** Complete state including all intermediate data
```bash
python main.py --query "chip shortage" --output results.json
```

### `--metrics`
**Shows:** Total token usage, cost, response times
```bash
python main.py --metrics
```

### `--disable-reflection --disable-cot`
**Shows:** Runs without optional patterns (saves tokens/cost)
```bash
python main.py --query "chip shortage" --disable-reflection --disable-cot
```

---

## ⚙️ CONFIGURATION FILES

| File | What It Controls |
|------|------------------|
| [config/prompts.py](config/prompts.py) | All 9 LLM prompts |
| [config/risk_categories.py](config/risk_categories.py) | Keywords for risk categorization |
| [config/config.yaml](config/config.yaml) | General settings, success criteria |
| [config/models.yaml](config/models.yaml) | LLM provider, model names, temperature |
| [.env](.env) | API keys (Groq, NewsAPI, OpenRouter) |

---

## 📊 TOKEN BUDGET BREAKDOWN

**Typical query: "chip shortage impact"**

| Node | Input Tokens | Output Tokens | Why |
|------|--------------|---------------|-----|
| Logistics Specialist | ~1,200 | ~400 | Top 3 articles + prompt |
| Manufacturing Specialist | ~1,200 | ~400 | Top 3 articles + prompt |
| Compliance Specialist | ~1,200 | ~400 | Top 3 articles + prompt |
| Cybersecurity Specialist | ~1,200 | ~400 | Top 3 articles + prompt |
| Synthesis | ~2,500 | ~600 | All 4 specialist reports |
| **TOTAL** | **~8,300** | **~2,200** | **10,500 tokens per query** |

**With Reflection:** +20% tokens (critique + improvement)

**With Chain-of-Thought:** +15% tokens (6-step reasoning)

**Cost estimate (Groq free tier):**
- Free tier: 14,400 requests/day for 8B model
- Your system: ~10,500 tokens/query
- Can run ~1,300 queries/day within free tier

---

**Quick Reference Created:** December 26, 2025
