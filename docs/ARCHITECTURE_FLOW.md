# Architecture Flow & Pipeline - Complete Visual Guide

## 🎯 SIMPLE FLOW (What Happens When You Run a Query)

```
USER QUERY
    ↓
┌───────────────────────────────────────────────────────────────┐
│ "chip shortage impact on automotive industry"                 │
└───────────────────────────────────────────────────────────────┘
    ↓
    ↓ (1) NEWS RETRIEVAL NODE
    ↓
┌───────────────────────────────────────────────────────────────┐
│ NewsAPI fetches 18 articles about chip shortage               │
│ [src/tools/news_retrieval.py]                                 │
│ Context Engineering Point #1: Limit to 20 articles max        │
└───────────────────────────────────────────────────────────────┘
    ↓
    ↓ (2) RISK CATEGORIZATION NODE (NO LLM - Rule-based)
    ↓
┌───────────────────────────────────────────────────────────────┐
│ Keywords match:                                                │
│ - "shortage" → supply_issues (HIGH severity)                   │
│ - "production delays" → operational_issues (MEDIUM)            │
│ [src/tools/risk_categorizer.py]                               │
│ [config/risk_categories.py] ← Keywords defined here           │
└───────────────────────────────────────────────────────────────┘
    ↓
    ↓ (3) SUPERVISOR NODE (Rule-based routing)
    ↓
┌───────────────────────────────────────────────────────────────┐
│ Counts severity:                                               │
│ - 3+ HIGH risks → Route to ALL 4 specialists                   │
│ - 1-2 HIGH risks → Route to SUBSET (logistics, manufacturing)  │
│ - Only MEDIUM/LOW → Route to MINIMAL (logistics only)          │
│ [src/graph/nodes.py:95-140] supervisor_node()                 │
│ [src/graph/routing.py:13-41] route_to_specialists()           │
└───────────────────────────────────────────────────────────────┘
    ↓
    ↓ (4) SPECIALIST NODES (Parallel execution)
    ↓
    ├──────────────┬──────────────┬──────────────┬──────────────┐
    ↓              ↓              ↓              ↓              ↓
┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐       ┌─────────┐
│LOGISTICS│  │MANUFACT │  │COMPLIAN │  │CYBERSEC │       │REFLECTIO│
│         │  │URING    │  │CE       │  │URITY    │       │N (opt.) │
└─────────┘  └─────────┘  └─────────┘  └─────────┘       └─────────┘
    ↓              ↓              ↓              ↓              ↓
[PROMPT]      [PROMPT]      [PROMPT]      [PROMPT]      [PROMPT]
    ↓              ↓              ↓              ↓              ↓
Context Engineering Point #2: Each specialist gets only 3 articles
    ↓              ↓              ↓              ↓              ↓
LLM Call      LLM Call      LLM Call      LLM Call      LLM Call
    ↓              ↓              ↓              ↓              ↓
JSON Output   JSON Output   JSON Output   JSON Output   Improved
    └──────────────┴──────────────┴──────────────┴──────────────┘
                                  ↓
                    (5) SYNTHESIS NODE (Combines all reports)
                                  ↓
            ┌─────────────────────────────────────────────┐
            │ Chain-of-Thought (optional) - 6 steps       │
            │ [src/agents/cot_agent.py]                   │
            │ Context Engineering Point #3: Show reasoning│
            └─────────────────────────────────────────────┘
                                  ↓
            ┌─────────────────────────────────────────────┐
            │ Synthesis combines all specialist reports   │
            │ [SYNTHESIS_PROMPT from config/prompts.py]   │
            │ [src/graph/nodes.py:292-401]                │
            └─────────────────────────────────────────────┘
                                  ↓
            ┌─────────────────────────────────────────────┐
            │ FINAL ANALYSIS (JSON output)                │
            │ - overall_risk_level                        │
            │ - executive_summary                         │
            │ - critical_findings                         │
            │ - prioritized_recommendations               │
            └─────────────────────────────────────────────┘
                                  ↓
                      FORMATTED OUTPUT TO USER
```

---

## 📍 WHERE PROMPTS ARE USED (Every LLM Call Location)

### Location Map in Your Codebase

| LLM Call | Where Used | Which Prompt | File Location |
|----------|-----------|--------------|---------------|
| **Supervisor** | Routing decision | `SUPERVISOR_ROUTING_PROMPT` | [config/prompts.py:7-26](config/prompts.py#L7-L26) |
| **Logistics Specialist** | Analyze transportation | `LOGISTICS_SPECIALIST_PROMPT` | [config/prompts.py:28-68](config/prompts.py#L28-L68) |
| **Manufacturing Specialist** | Analyze production | `MANUFACTURING_SPECIALIST_PROMPT` | [config/prompts.py:70-111](config/prompts.py#L70-L111) |
| **Compliance Specialist** | Analyze regulations | `COMPLIANCE_SPECIALIST_PROMPT` | [config/prompts.py:113-154](config/prompts.py#L113-L154) |
| **Cybersecurity Specialist** | Analyze threats | `CYBERSECURITY_SPECIALIST_PROMPT` | [config/prompts.py:156-197](config/prompts.py#L156-L197) |
| **Synthesis** | Combine all reports | `SYNTHESIS_PROMPT` | [config/prompts.py:199-242](config/prompts.py#L199-L242) |
| **Reflection** | Critique & improve | `REFLECTION_PROMPT` | [config/prompts.py:244-276](config/prompts.py#L244-L276) |
| **Chain-of-Thought** | Step-by-step reasoning | `COT_PROMPT` | [config/prompts.py:278-327](config/prompts.py#L278-L327) |
| **LLM Judge** | Quality evaluation | `LLM_JUDGE_PROMPT` | [config/prompts.py:329-360](config/prompts.py#L329-L360) |

### How Prompts Work (Format Explained)

**Every prompt follows this pattern:**

```python
# Example: Logistics Specialist Prompt
LOGISTICS_SPECIALIST_PROMPT = """You are a Logistics Supply Chain Specialist.

Analyze the following supply chain risks focusing on LOGISTICS and TRANSPORTATION impacts ONLY.

Query: {query}                          ← Placeholder filled at runtime

Relevant Articles:
{articles}                              ← Context from ContextManager

Other Specialist Insights (if available):
{other_insights}                        ← Reports from other specialists

Focus Areas:                            ← Guides LLM on what to look for
- Transportation disruptions
- Shipping delays
- Port congestion
- Route availability

Output MUST be valid JSON in this EXACT format:  ← Format constraint
{{
    "risk_level": "high|medium|low",
    "findings": ["finding 1", "finding 2"],
    "recommendations": ["rec 1", "rec 2"],
    "confidence_score": 0.0-1.0
}}

CRITICAL: Findings must be SPECIFIC.  ← Guardrails

JSON Output:"""
```

**What gets filled in (Placeholder → Actual Data):**

```python
# In src/agents/specialist_agents.py:50
prompt = LOGISTICS_SPECIALIST_PROMPT.format(
    query="chip shortage impact on automotive",       # User query
    articles=curated_context,                          # Top 3 articles (from ContextManager)
    other_insights=str(other_reports)                  # Other specialist findings
)
```

---

## 🔧 CONTEXT ENGINEERING: Where and Why

### What is Context Engineering?

**Problem:** LLMs have limited context windows (e.g., 8k, 128k tokens), but only effectively use 20-30% of stated window.

**Solution:** Aggressively filter, prune, and prioritize what goes into the LLM prompt.

### 3 Context Engineering Points in Your System

#### **Point #1: News Retrieval Limit**
- **Location:** [src/tools/news_retrieval.py:42](src/tools/news_retrieval.py#L42)
- **What:** Limit to 20 articles max from NewsAPI
- **Why:** NewsAPI can return 100+ results, but LLM can't process them all effectively
- **Code:**
```python
def fetch_articles(self, query: str, max_articles: int = 20):
    # Fetch from NewsAPI
    articles = newsapi.get_everything(q=query, page_size=max_articles)
    return articles[:max_articles]  # Hard limit
```

#### **Point #2: Specialist Context Curation**
- **Location:** [src/context/manager.py:40-80](src/context/manager.py#L40-L80)
- **What:** Each specialist gets ONLY top 3 most relevant articles
- **Why:** Sending all 20 articles to every specialist wastes tokens on irrelevant data
- **Code:**
```python
class ContextManager:
    MAX_ARTICLES_PER_CONTEXT = 3  # ← Hard limit

    def prepare_specialist_context(self, query, articles, prior_reports):
        # Step 1: Rank articles by keyword overlap with query
        relevant_articles = self._select_top_articles(query, articles, 3)

        # Step 2: Format only top 3
        articles_text = self._format_articles(relevant_articles)

        # Step 3: Summarize other specialist reports (not full text)
        reports_summary = self._summarize_reports(prior_reports)

        # Step 4: Count tokens
        token_count = self.count_tokens(full_context)

        # Step 5: Truncate if still too large
        if token_count > 4000:
            full_context = self.truncate_smart(full_context, 4000)

        return full_context
```

**How it selects top 3:**
```python
def _select_top_articles(self, query, articles, top_n=3):
    query_keywords = set(query.lower().split())

    # Score each article by keyword overlap
    scored_articles = []
    for article in articles:
        text = article['title'] + ' ' + article['description']
        text_words = set(text.lower().split())

        overlap = len(query_keywords & text_words)  # Count matches
        scored_articles.append((overlap, article))

    # Sort by score, return top 3
    scored_articles.sort(key=lambda x: x[0], reverse=True)
    return [article for _, article in scored_articles[:3]]
```

#### **Point #3: Token Counting & Truncation**
- **Location:** [src/context/manager.py:169-212](src/context/manager.py#L169-L212)
- **What:** Use tiktoken library to count exact tokens, truncate if over budget
- **Why:** Prevents exceeding model's context window
- **Code:**
```python
def count_tokens(self, text: str) -> int:
    # Uses OpenAI's tiktoken library for accurate count
    encoding = tiktoken.get_encoding("cl100k_base")
    return len(encoding.encode(text))

def truncate_smart(self, text: str, max_tokens: int) -> str:
    if self.count_tokens(text) <= max_tokens:
        return text

    # Truncate but preserve complete sentences
    target_chars = max_tokens * 4
    truncated = text[:target_chars]
    last_period = truncated.rfind('.')

    if last_period > target_chars * 0.8:
        truncated = truncated[:last_period + 1]

    return truncated + "\n\n[...truncated for length]"
```

### Why Context Engineering Matters

**Without context engineering:**
```
Specialist receives 20 articles (15,000 tokens) → LLM overwhelmed → Poor analysis
Cost: 15,000 input tokens × $0.0001 = $0.0015 per specialist
```

**With context engineering:**
```
Specialist receives 3 articles (1,200 tokens) → LLM focused → High-quality analysis
Cost: 1,200 input tokens × $0.0001 = $0.00012 per specialist
Savings: 92% fewer tokens!
```

---

## 🔀 DETAILED NODE FLOW (What Each Part Does)

### Node 1: News Retrieval
- **Function:** `news_retrieval_node()` in [src/graph/nodes.py:27-56](src/graph/nodes.py#L27-L56)
- **What it does:**
  1. Receives user query from state
  2. Calls NewsAPI via `NewsRetrievalTool`
  3. Fetches up to 20 articles (context engineering point #1)
  4. Updates state with `news_articles` list
  5. Updates metadata with article count
- **Output:** State with `news_articles: [article1, article2, ...]`

### Node 2: Risk Categorization
- **Function:** `risk_categorization_node()` in [src/graph/nodes.py:59-92](src/graph/nodes.py#L59-L92)
- **What it does:**
  1. Reads articles from state
  2. Uses `RiskCategorizerTool` (NO LLM - just keyword matching)
  3. Matches keywords from [config/risk_categories.py](config/risk_categories.py)
  4. Categorizes each article into risk types
  5. Counts severity (high/medium/low)
- **Output:** State with `categorized_risks: {...}` and `risk_summary: {...}`
- **Example:**
```python
categorized_risks = {
    'facility_incident': [
        {'title': 'TSMC fab fire', 'severity': 'high', 'matched_keywords': ['fire', 'shutdown']}
    ],
    'supply_issues': [
        {'title': 'Chip shortage', 'severity': 'high', 'matched_keywords': ['shortage']}
    ]
}
risk_summary = {
    'by_severity': {'high': 2, 'medium': 0, 'low': 0}
}
```

### Node 3: Supervisor
- **Function:** `supervisor_node()` in [src/graph/nodes.py:95-140](src/graph/nodes.py#L95-L140)
- **What it does:**
  1. Reads `risk_summary` from state
  2. Counts HIGH severity risks
  3. Makes routing decision:
     - `3+ HIGH` → Route to ALL 4 specialists
     - `1-2 HIGH` → Route to SUBSET (logistics, manufacturing)
     - `0 HIGH` → Route to MINIMAL (logistics only)
  4. Updates state with `specialists_to_invoke: ['logistics', 'manufacturing', ...]`
- **Output:** State with list of specialists to run

### Node 4: Specialist Nodes (4 parallel nodes)
- **Functions:**
  - `logistics_specialist_node()` [src/graph/nodes.py:143-178](src/graph/nodes.py#L143-L178)
  - `manufacturing_specialist_node()` [src/graph/nodes.py:181-215](src/graph/nodes.py#L181-L215)
  - `compliance_specialist_node()` [src/graph/nodes.py:218-252](src/graph/nodes.py#L218-L252)
  - `cybersecurity_specialist_node()` [src/graph/nodes.py:255-289](src/graph/nodes.py#L255-L289)

**What each specialist node does:**
1. Checks if it should run (based on supervisor decision)
2. If skipped: Returns minimal update
3. If running:
   - Creates specialist agent instance
   - Creates context manager instance
   - Calls `context_manager.prepare_specialist_context()` (context engineering point #2)
   - Gets top 3 most relevant articles
   - Formats prompt with placeholders filled
   - Calls LLM via `llm_engine.invoke_with_json(prompt)`
   - Validates JSON output
   - Retries up to 3 times if invalid
4. Updates state with `specialist_reports: {'logistics': {...}, 'manufacturing': {...}}`

**Example specialist execution:**
```python
# In logistics_specialist_node()
llm_engine = LLMEngine('analysis')           # Initialize LLM
context_manager = ContextManager()           # Initialize context manager
agent = create_specialist_agent('logistics', llm_engine, context_manager)

context = {
    'articles': state['news_articles'],      # All 20 articles
    'specialist_reports': state.get('specialist_reports', {})
}

result = agent.execute_with_guardrails(query, context)  # This does:
    # 1. prepare_specialist_context() → top 3 articles (context engineering)
    # 2. Format LOGISTICS_SPECIALIST_PROMPT with query, articles, insights
    # 3. invoke_with_json() → LLM call
    # 4. Parse JSON response
    # 5. Validate output (check required fields, domain keywords, length)
    # 6. If validation fails, retry up to 3 times
    # 7. Return result or fallback

# Update state
return {
    'specialist_reports': {'logistics': result}
}
```

### Node 5: Synthesis
- **Function:** `synthesis_node()` in [src/graph/nodes.py:292-401](src/graph/nodes.py#L292-L401)
- **What it does:**
  1. Reads all `specialist_reports` from state
  2. **Optional:** Runs Chain-of-Thought agent first (if enabled)
     - Shows 6-step reasoning process
     - [src/agents/cot_agent.py:87-125](src/agents/cot_agent.py#L87-L125)
  3. Formats `SYNTHESIS_PROMPT` with all specialist reports
  4. Calls LLM to combine reports into unified analysis
  5. **Optional:** Runs Reflection agent (if enabled)
     - Critiques initial synthesis
     - Generates improved version
     - [src/agents/reflection_agent.py](src/agents/reflection_agent.py)
  6. Updates state with `final_analysis: {...}`
- **Output:** Final analysis with:
  - `overall_risk_level`
  - `executive_summary`
  - `critical_findings`
  - `prioritized_recommendations`

---

## 🧠 PROMPT FORMAT ANATOMY

### Every Prompt Has 4 Parts

```python
SPECIALIST_PROMPT = """
┌─────────────────────────────────────────────────────────────┐
│ PART 1: ROLE DEFINITION (Who the LLM should act as)         │
└─────────────────────────────────────────────────────────────┘
You are a Logistics Supply Chain Specialist.

┌─────────────────────────────────────────────────────────────┐
│ PART 2: TASK DESCRIPTION (What the LLM should do)           │
└─────────────────────────────────────────────────────────────┘
Analyze the following supply chain risks focusing on LOGISTICS and
TRANSPORTATION impacts ONLY.

Query: {query}
Relevant Articles: {articles}
Other Specialist Insights: {other_insights}

Focus Areas:
- Transportation disruptions
- Shipping delays

┌─────────────────────────────────────────────────────────────┐
│ PART 3: FORMAT CONSTRAINT (Exact JSON structure required)   │
└─────────────────────────────────────────────────────────────┘
Output MUST be valid JSON in this EXACT format:
{{
    "risk_level": "high|medium|low",
    "findings": ["finding 1", "finding 2"],
    "recommendations": ["rec 1", "rec 2"],
    "confidence_score": 0.0-1.0
}}

┌─────────────────────────────────────────────────────────────┐
│ PART 4: GUARDRAILS (Quality requirements)                   │
└─────────────────────────────────────────────────────────────┘
CRITICAL: Findings must be SPECIFIC (include locations, companies, dates).
Recommendations must be ACTIONABLE (not generic advice).

JSON Output:"""
```

### Why This Format?

**Without format constraints:**
```
LLM Output: "There are some logistics issues that might affect shipping..."
Problem: Unstructured, can't parse, not actionable
```

**With format constraints:**
```json
{
    "risk_level": "high",
    "findings": [
        "Port of Los Angeles congestion causing 15-day delays for container shipments",
        "TSMC Taiwan fab shutdown impacts 30% of automotive chip supply"
    ],
    "recommendations": [
        "Reroute shipments to Port of Vancouver to avoid LA congestion",
        "Activate backup supplier Samsung foundry for automotive chips"
    ],
    "confidence_score": 0.85
}
```
**Result:** Structured, parsable, specific, actionable ✅

---

## 🔄 STATE MANAGEMENT (The "Whiteboard")

### What is State?

**State is a shared dictionary** that all nodes read from and write to.

Think of it like a **whiteboard in a conference room:**
- Each expert (node) reads what's on the whiteboard
- Each expert adds their findings to the whiteboard
- Next expert sees all previous findings

### State Structure

```python
# Defined in src/graph/state.py
AgentState = {
    # User input
    'query': str,                          # "chip shortage impact"

    # News data
    'news_articles': List[Dict],           # [article1, article2, ...]

    # Risk categorization
    'categorized_risks': Dict,             # {risk_type: [articles]}
    'risk_summary': Dict,                  # {by_severity: {high: 2, ...}}

    # Routing decisions
    'specialists_to_invoke': List[str],    # ['logistics', 'manufacturing']
    'next_action': str,                    # 'specialists' | 'synthesis'

    # Specialist outputs
    'specialist_reports': Dict,            # {'logistics': {...}, 'manufacturing': {...}}

    # Advanced patterns
    'enable_reflection': bool,             # True/False
    'enable_cot': bool,                    # True/False
    'cot_reasoning': Dict,                 # Chain-of-thought steps
    'reflection_critique': Dict,           # Reflection critique & improvements

    # Final output
    'final_analysis': Dict,                # Final synthesis

    # Metadata
    'metadata': Dict,                      # {articles_count: 18, routing_decision: 'all', ...}
    'errors': List[str]                    # Any errors encountered
}
```

### How State Updates Work

```python
# Node 1: News Retrieval
def news_retrieval_node(state):
    articles = fetch_news(state['query'])
    return {
        'news_articles': articles,              # Updates state['news_articles']
        'metadata': {'articles_count': len(articles)}
    }

# Node 2: Risk Categorization (reads news_articles from state)
def risk_categorization_node(state):
    articles = state['news_articles']          # Reads from state
    categorized = categorize(articles)
    return {
        'categorized_risks': categorized       # Updates state
    }

# Node 3: Supervisor (reads categorized_risks from state)
def supervisor_node(state):
    risks = state['categorized_risks']         # Reads from state
    specialists = decide_routing(risks)
    return {
        'specialists_to_invoke': specialists   # Updates state
    }
```

**LangGraph automatically merges these updates into the state dictionary.**

---

## 📊 COMPLETE EXECUTION TRACE (What You See in Logs)

### Command:
```bash
python main.py --query "chip shortage" --log-level DEBUG
```

### Log Output with Explanations:

```
INFO - === NEWS RETRIEVAL NODE ===
INFO - Cache MISS for query: chip shortage
INFO - Fetching articles from NewsAPI
INFO - Retrieved 18 articles
→ [Context Engineering #1: Limited to 20 max]

INFO - === RISK CATEGORIZATION NODE ===
DEBUG - Categorizing 18 articles using keyword matching
DEBUG - Article 1: matched ['shortage'] → supply_issues (HIGH)
DEBUG - Article 2: matched ['delay', 'production'] → operational_issues (MEDIUM)
INFO - Categorized 18 articles
INFO - Risk summary: {'high': 3, 'medium': 2, 'low': 0}
→ [No LLM used - pure keyword matching]

INFO - === SUPERVISOR NODE ===
DEBUG - High severity risks: 3
DEBUG - Routing decision: all → ['logistics', 'manufacturing', 'compliance', 'cybersecurity']
INFO - Routing to specialists: ['logistics', 'manufacturing', 'compliance', 'cybersecurity']
→ [Rule-based: 3+ HIGH = all specialists]

INFO - === LOGISTICS SPECIALIST NODE ===
DEBUG - Preparing specialist context
DEBUG - Selecting top 3 articles from 18 total
DEBUG - Article scores: [(8, article1), (6, article2), (5, article3), ...]
DEBUG - Selected articles: [article1, article2, article3]
→ [Context Engineering #2: Top 3 only]
DEBUG - Context token count: 1,245 tokens
→ [Context Engineering #3: Token counting]
DEBUG - Invoking LLM with LOGISTICS_SPECIALIST_PROMPT
DEBUG - LLM response received (attempt 1/3)
DEBUG - Validating JSON output
DEBUG - Validation passed: logistics keywords found, 350 characters, 3 recommendations
INFO - Logistics analysis complete
→ [Prompt used: config/prompts.py:28-68]

INFO - === MANUFACTURING SPECIALIST NODE ===
[... same process as logistics ...]

INFO - === COMPLIANCE SPECIALIST NODE ===
[... same process ...]

INFO - === CYBERSECURITY SPECIALIST NODE ===
[... same process ...]

INFO - === SYNTHESIS NODE ===
DEBUG - Chain-of-thought enabled, running CoT agent
INFO - Applying chain-of-thought pattern for structured reasoning
DEBUG - Step 1: UNDERSTAND THE QUERY
DEBUG - Step 2: DATA ASSESSMENT
DEBUG - Step 3: RISK IDENTIFICATION
DEBUG - Step 4: IMPACT ANALYSIS
DEBUG - Step 5: RECOMMENDATION DEVELOPMENT
DEBUG - Step 6: CONFIDENCE EVALUATION
INFO - Chain-of-thought complete - 6 steps
→ [Optional: CoT shows reasoning steps]

DEBUG - Preparing synthesis context
DEBUG - Invoking LLM with SYNTHESIS_PROMPT
DEBUG - LLM response received

INFO - Applying reflection pattern to improve analysis
DEBUG - Reflection critique: identified 2 blind spots, 1 weak recommendation
DEBUG - Improved analysis generated
INFO - Reflection complete - analysis improved
→ [Optional: Reflection improves output]

INFO - Synthesis complete
```

---

## 🎯 SUMMARY: KEY CONCEPTS

### 1. Nodes
- **Definition:** Python functions that process state
- **Purpose:** Break workflow into discrete steps
- **Example:** `news_retrieval_node()`, `logistics_specialist_node()`

### 2. State
- **Definition:** Shared dictionary ("whiteboard")
- **Purpose:** Pass data between nodes
- **Example:** `state['news_articles']`, `state['specialist_reports']`

### 3. Prompts
- **Definition:** Text templates with placeholders
- **Purpose:** Instruct LLM what to do and what format to return
- **Location:** [config/prompts.py](config/prompts.py)
- **Format:** Role + Task + JSON Schema + Guardrails

### 4. Context Engineering
- **Definition:** Filtering/pruning data to fit LLM context window
- **Purpose:** Save tokens, improve quality, reduce cost
- **3 Points:**
  1. Limit news to 20 articles
  2. Give each specialist top 3 articles only
  3. Count tokens and truncate if needed

### 5. Agents
- **Definition:** Classes that encapsulate domain expertise
- **Purpose:** Analyze specific domain (logistics, manufacturing, etc.)
- **Example:** `LogisticsSpecialistAgent` in [src/agents/specialist_agents.py](src/agents/specialist_agents.py)

### 6. LLM Calls
- **Where:** Every specialist, synthesis, reflection, CoT
- **How:** `llm_engine.invoke_with_json(prompt)` in [src/llm_engine.py](src/llm_engine.py)
- **Guardrails:** Retry 3 times if JSON invalid, fallback if all fail

---

## 🛠️ DEBUGGING CHEAT SHEET

### See What Each Node Does
```bash
python main.py --query "chip shortage" --log-level DEBUG
```

### Pause Before Each Node
```bash
python main.py --query "chip shortage" --dev
```
You'll see:
```
About to execute: logistics_specialist
Current state: 18 articles, 0 specialist reports
Proceed? (y/n/skip):
```

### See Full State at Each Step
```bash
python main.py --query "chip shortage" --output results.json
```
Then open `results.json` to see complete state including all intermediate data.

### Understand Token Usage
```bash
python main.py --metrics
```
Shows total tokens used across all LLM calls.

---

**Created:** December 26, 2025
**For:** Understanding complete architecture flow and context engineering
