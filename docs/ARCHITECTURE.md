# Supply Chain Risk Assessment System - Architecture Documentation

## Table of Contents
1. [System Overview](#system-overview)
2. [Core Architecture Principles](#core-architecture-principles)
3. [LangGraph-Based Design](#langgraph-based-design)
4. [Multi-Agent System](#multi-agent-system)
5. [Context Engineering](#context-engineering)
6. [Rate Limiting Strategy](#rate-limiting-strategy)
7. [Evaluation & Guardrails](#evaluation--guardrails)
8. [Human-in-the-Loop](#human-in-the-loop)
9. [Metrics & Monitoring](#metrics--monitoring)
10. [Implementation Details](#implementation-details)

---

## System Overview

The Supply Chain Risk Assessment System is a production-grade multi-agent LLM application that analyzes news articles to identify, categorize, and assess supply chain disruption risks.

**Key Features:**
- LangGraph state machine architecture (not manual orchestration)
- Hierarchical supervisor pattern for controlled agent routing
- Smart rate limiting with automatic failover (Groq -> OpenRouter)
- Per-node validation with guardrails
- Context engineering for token efficiency
- Human-in-the-loop development mode
- Business and technical metrics tracking

**Tech Stack:**
- LangGraph for workflow orchestration
- Groq (primary LLM provider, free tier)
- OpenRouter (fallback provider, free tier)
- NewsAPI for real-time news retrieval
- Python 3.11+

---

## Core Architecture Principles

### 1. LangGraph Over Manual Orchestration

**Why LangGraph?**
- Built-in state management across nodes
- Automatic memory handling
- Human-in-the-loop interrupts
- Conditional routing based on state
- Better debugging and visualization

**NOT This (Manual Orchestration):**
```python
# Manual function calls - hard to debug, no state management
news = fetch_news(query)
risks = categorize_risks(news)
if risks['severity'] == 'high':
    logistics_report = logistics_agent(risks)
    manufacturing_report = manufacturing_agent(risks)
final = synthesize([logistics_report, manufacturing_report])
```

**YES This (LangGraph State Graph):**
```python
from langgraph.graph import StateGraph, END

workflow = StateGraph(AgentState)

# Define nodes
workflow.add_node("news_retrieval", fetch_news_node)
workflow.add_node("risk_categorization", categorize_risks_node)
workflow.add_node("logistics_specialist", logistics_agent_node)
workflow.add_node("manufacturing_specialist", manufacturing_agent_node)
workflow.add_node("synthesis", synthesis_node)

# Conditional routing based on state
workflow.add_conditional_edges(
    "risk_categorization",
    route_to_specialists,  # Function that decides routing
    {
        "high_severity": ["logistics_specialist", "manufacturing_specialist"],
        "medium_severity": ["logistics_specialist"],
        "low_severity": "synthesis"
    }
)

# Compile and run
app = workflow.compile()
result = app.invoke(initial_state)
```

### 2. Hierarchical Supervisor Pattern

**Structure:**
```
User Query
    |
    v
Supervisor Agent (Orchestrator)
    |
    +----> News Retrieval Tool
    |
    +----> Risk Categorization Agent
    |
    +----> Specialist Agents (parallel if high severity)
    |      - Logistics Specialist
    |      - Manufacturing Specialist
    |      - Compliance Specialist
    |      - Cybersecurity Specialist
    |
    +----> Synthesis Agent
    |
    v
Final Report
```

**Supervisor Responsibilities:**
- Receives user query
- Routes to appropriate specialists based on risk severity
- Does NOT perform analysis itself
- Synthesizes specialist outputs
- Controls workflow progression

**Worker Agent Responsibilities:**
- Receive focused tasks from supervisor
- Perform domain-specific analysis
- Return structured outputs to supervisor
- Cannot communicate directly with each other

**Why This Pattern?**
- Controlled routing (not pure ReAct where agents decide)
- Not fixed chain (1->2->3) - dynamic based on state
- Easier debugging (know which agent produced what)
- Per-node evaluation possible

### 3. Tools as Graph Nodes

**LangChain Tool Pattern (Avoid):**
```python
from langchain.agents import Tool

tools = [
    Tool(
        name="get_news",
        func=fetch_news,
        description="Fetch news articles"
    )
]
agent = create_react_agent(llm=llm, tools=tools)
# Agent decides when to call tools - hard to control
```

**LangGraph Node Pattern (Preferred):**
```python
from langgraph.prebuilt import ToolNode

@tool
def get_news_tool(query: str) -> List[Article]:
    """Fetch news articles about supply chain risks"""
    # NewsAPI call here
    return articles

# Tool is just another node
workflow.add_node("news_tool", get_news_tool)

# Supervisor explicitly routes to tool
workflow.add_edge("supervisor", "news_tool")
```

**Benefits:**
- Explicit control over tool execution
- Per-tool validation and retries
- Clear flow visualization
- Easier testing

---

## LangGraph-Based Design

### State Schema

```python
from typing import TypedDict, List, Dict, Annotated
from langgraph.graph import add_messages

class AgentState(TypedDict):
    """Global state shared across all nodes."""

    # User input
    query: str

    # News retrieval
    news_articles: List[Dict]
    news_count: int

    # Risk categorization
    risk_categories: Dict[str, List[str]]
    severity_level: str  # "high", "medium", "low"

    # Specialist reports
    logistics_report: Dict
    manufacturing_report: Dict
    compliance_report: Dict
    cybersecurity_report: Dict

    # Synthesis
    final_analysis: str
    recommendations: List[str]

    # Metadata
    messages: Annotated[List, add_messages]
    validation_flags: Dict[str, bool]
    retry_counts: Dict[str, int]
```

### Node Definitions

**1. News Retrieval Node**
```python
def fetch_news_node(state: AgentState) -> AgentState:
    """Fetch news articles from NewsAPI."""
    query = state['query']

    # Pre-validation
    if not query or len(query) < 3:
        state['validation_flags']['news_retrieval'] = False
        return state

    # Fetch news
    articles = newsapi.get_everything(
        q=query,
        language='en',
        sort_by='publishedAt',
        page_size=20
    )

    # Post-validation
    if len(articles) == 0:
        state['validation_flags']['news_retrieval'] = False
        state['news_articles'] = []
    else:
        state['validation_flags']['news_retrieval'] = True
        state['news_articles'] = articles
        state['news_count'] = len(articles)

    return state
```

**2. Risk Categorization Node**
```python
def categorize_risks_node(state: AgentState) -> AgentState:
    """Categorize risks and determine severity."""
    llm_engine = LLMEngine(role='supervisor')

    articles_summary = summarize_articles(state['news_articles'])

    prompt = f"""
    Analyze these supply chain news articles and categorize risks.

    Articles: {articles_summary}

    Categorize risks into: logistics, manufacturing, compliance, cybersecurity.
    Determine overall severity: high, medium, low.

    Output JSON:
    {{
        "categories": {{"logistics": [...], "manufacturing": [...], ...}},
        "severity": "high|medium|low",
        "reasoning": "..."
    }}
    """

    response = llm_engine.invoke_with_json(prompt)

    # Post-validation
    if validate_categorization(response):
        state['risk_categories'] = response['categories']
        state['severity_level'] = response['severity']
        state['validation_flags']['categorization'] = True
    else:
        # Fallback
        state['validation_flags']['categorization'] = False

    return state
```

**3. Routing Function**
```python
def route_to_specialists(state: AgentState) -> List[str]:
    """
    Conditional routing based on severity and categories.

    Returns list of specialist nodes to execute.
    """
    severity = state.get('severity_level', 'low')
    categories = state.get('risk_categories', {})

    specialists = []

    if severity == 'high':
        # High severity - call all relevant specialists
        if categories.get('logistics'):
            specialists.append('logistics_specialist')
        if categories.get('manufacturing'):
            specialists.append('manufacturing_specialist')
        if categories.get('compliance'):
            specialists.append('compliance_specialist')
        if categories.get('cybersecurity'):
            specialists.append('cybersecurity_specialist')

    elif severity == 'medium':
        # Medium severity - call primary specialists only
        if categories.get('logistics'):
            specialists.append('logistics_specialist')
        if categories.get('manufacturing'):
            specialists.append('manufacturing_specialist')

    else:  # low severity
        # Skip specialists, go straight to synthesis
        specialists = ['synthesis']

    return specialists if specialists else ['synthesis']
```

**4. Specialist Node (Example: Logistics)**
```python
def logistics_specialist_node(state: AgentState) -> AgentState:
    """Analyze logistics-specific risks."""
    llm_engine = LLMEngine(role='specialists')

    # Get relevant articles
    relevant_articles = filter_by_category(
        state['news_articles'],
        state['risk_categories']['logistics']
    )

    # Limit to top 3 for context management
    relevant_articles = relevant_articles[:3]

    prompt = f"""
    You are a logistics risk expert. Analyze these articles for supply chain logistics risks.

    Articles: {format_articles(relevant_articles)}

    Provide:
    1. Key logistics risks identified
    2. Impact assessment (1-10 scale)
    3. Affected regions/routes
    4. Mitigation recommendations

    Output JSON with these fields.
    """

    response = llm_engine.invoke_with_json(prompt)

    # Validation
    if validate_specialist_report(response, 'logistics'):
        state['logistics_report'] = response
        state['validation_flags']['logistics'] = True
    else:
        # Retry logic handled by guardrails
        state['retry_counts']['logistics'] = state.get('retry_counts', {}).get('logistics', 0) + 1

    return state
```

**5. Synthesis Node**
```python
def synthesis_node(state: AgentState) -> AgentState:
    """Synthesize all specialist reports into final analysis."""
    llm_engine = LLMEngine(role='synthesis')

    # Collect all specialist reports
    reports = {
        'logistics': state.get('logistics_report'),
        'manufacturing': state.get('manufacturing_report'),
        'compliance': state.get('compliance_report'),
        'cybersecurity': state.get('cybersecurity_report')
    }

    # Filter out None values
    reports = {k: v for k, v in reports.items() if v is not None}

    prompt = f"""
    Synthesize these specialist risk assessments into a comprehensive report.

    Specialist Reports: {json.dumps(reports, indent=2)}

    Provide:
    1. Executive summary
    2. Top 5 critical risks (ranked)
    3. Cross-functional dependencies
    4. Actionable recommendations
    5. Timeline for mitigation

    Format as structured report.
    """

    response = llm_engine.invoke(prompt)

    state['final_analysis'] = response
    state['validation_flags']['synthesis'] = True

    return state
```

### Graph Assembly

```python
from langgraph.graph import StateGraph, END

def create_supply_chain_graph():
    """Create the complete LangGraph workflow."""

    # Initialize graph
    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("news_retrieval", fetch_news_node)
    workflow.add_node("risk_categorization", categorize_risks_node)
    workflow.add_node("logistics_specialist", logistics_specialist_node)
    workflow.add_node("manufacturing_specialist", manufacturing_specialist_node)
    workflow.add_node("compliance_specialist", compliance_specialist_node)
    workflow.add_node("cybersecurity_specialist", cybersecurity_specialist_node)
    workflow.add_node("synthesis", synthesis_node)

    # Entry point
    workflow.set_entry_point("news_retrieval")

    # Linear edges
    workflow.add_edge("news_retrieval", "risk_categorization")

    # Conditional routing from categorization to specialists
    workflow.add_conditional_edges(
        "risk_categorization",
        route_to_specialists,
        {
            "logistics_specialist": "logistics_specialist",
            "manufacturing_specialist": "manufacturing_specialist",
            "compliance_specialist": "compliance_specialist",
            "cybersecurity_specialist": "cybersecurity_specialist",
            "synthesis": "synthesis"
        }
    )

    # All specialists feed into synthesis
    workflow.add_edge("logistics_specialist", "synthesis")
    workflow.add_edge("manufacturing_specialist", "synthesis")
    workflow.add_edge("compliance_specialist", "synthesis")
    workflow.add_edge("cybersecurity_specialist", "synthesis")

    # Synthesis is the end
    workflow.add_edge("synthesis", END)

    # Compile
    app = workflow.compile()

    return app
```

---

## Multi-Agent System

### Agent Roles

**1. Supervisor Agent**
- **Purpose:** Orchestrate workflow, route to specialists
- **Model:** llama-3.1-8b-instant (fast, cheap)
- **Key Logic:** Severity assessment, routing decisions
- **Does NOT:** Perform deep analysis

**2. Specialist Agents**
- **Logistics Specialist:** Transportation, ports, warehousing risks
- **Manufacturing Specialist:** Production delays, factory issues
- **Compliance Specialist:** Regulatory changes, sanctions
- **Cybersecurity Specialist:** Cyber attacks, data breaches
- **Model:** llama-3.3-70b-versatile (deeper reasoning)
- **Execution:** Parallel when severity = high, selective otherwise

**3. Synthesis Agent**
- **Purpose:** Combine specialist reports into cohesive analysis
- **Model:** llama-3.3-70b-versatile
- **Key Tasks:** Cross-functional impact, prioritization, recommendations

**4. Judge Agent (Evaluation)**
- **Purpose:** Validate outputs at each node
- **Model:** llama-3.1-70b-versatile
- **Tasks:** Format compliance, content quality, hallucination detection

### Communication Flow

```
User Query
    |
    v
[News Retrieval Tool]
    |
    v
[Risk Categorization Agent]  <-- Supervisor logic
    |
    +---> [Severity Assessment]
    |
    +---> [Routing Decision]
           |
           +----> High Severity: All Specialists (parallel)
           +----> Medium Severity: Logistics + Manufacturing
           +----> Low Severity: Direct to Synthesis
    |
    v
[Specialist Agents] <-- Execute in parallel or selectively
    |
    v
[Synthesis Agent] <-- Waits for all specialists to finish
    |
    v
Final Report
```

**Key Principles:**
- Specialists do NOT communicate directly
- All communication through shared state
- Supervisor controls routing, not agents themselves
- Synthesis agent waits for ALL active specialists to complete

---

## Context Engineering

### The Problem

LLMs have limited **effective** context windows:
- Advertised: 8K-128K tokens
- Effective: 20-30% due to attention degradation
- Clutter: Tool metadata, chat history, repeated system prompts

**Example Context Bloat:**
```
[System Prompt: 500 tokens]
[Previous Chat: 3000 tokens]
[Tool Call Metadata: 1500 tokens]
[Actual Task Context: 500 tokens]  <-- Only this matters!
Total: 5500 tokens, but only 500 useful
```

### Context Management Strategy

**1. Context Pruning**
```python
class ContextManager:
    def __init__(self, max_tokens: int = 4000):
        self.max_tokens = max_tokens

    def prepare_context(self, query: str, history: List, tool_results: List) -> str:
        """Curate context to fit within token limit."""

        total_tokens = self._count_tokens(query, history, tool_results)

        if total_tokens > self.max_tokens:
            # Summarize old history
            history = self._summarize_history(history, keep_last_n=5)

            # Extract only key findings from tool results
            tool_results = self._extract_key_findings(tool_results)

            # Truncate if still over limit
            if self._count_tokens(query, history, tool_results) > self.max_tokens:
                history = history[-3:]  # Keep only last 3 interactions

        return self._format_context(query, history, tool_results)

    def _summarize_history(self, history: List, keep_last_n: int) -> List:
        """Summarize old conversations, keep recent ones verbatim."""
        if len(history) <= keep_last_n:
            return history

        old_history = history[:-keep_last_n]
        recent_history = history[-keep_last_n:]

        # Summarize old using LLM
        summary = self._llm_summarize(old_history)

        return [{"role": "summary", "content": summary}] + recent_history
```

**2. Per-Node Context Limits**

See [config.yaml:47-52](c:\Users\krish\Downloads\Supply_Chain_POC\config\config.yaml#L47-L52):
```yaml
context:
  max_tokens_per_node: 4000
  max_articles_per_specialist: 3  # Limit articles passed to each specialist
  enable_context_pruning: true
  summarization_threshold: 4000
```

**3. Article Filtering**
```python
def filter_articles_for_specialist(articles: List[Dict], category: str, max_articles: int = 3) -> List[Dict]:
    """
    Filter and rank articles by relevance to specialist domain.
    Pass only top N to specialist to save context.
    """
    # Score articles by relevance
    scored = []
    for article in articles:
        score = relevance_score(article, category)
        scored.append((score, article))

    # Sort by score descending
    scored.sort(reverse=True, key=lambda x: x[0])

    # Return top N
    return [article for score, article in scored[:max_articles]]
```

**4. Memory Hierarchy**

```python
class MemoryManager:
    """
    Three-tier memory system for context management.
    """

    def __init__(self):
        self.working_memory = {}  # Current query only
        self.short_term = deque(maxlen=10)  # Last 10 interactions (summarized)
        self.long_term = {}  # Keyword-indexed patterns

    def add_interaction(self, query: str, response: str):
        """Add to memory with automatic tiering."""

        # Working memory: Current only
        self.working_memory = {"query": query, "response": response}

        # Short-term: Summarize and append
        summary = self._summarize_interaction(query, response)
        self.short_term.append(summary)

        # Long-term: Extract and index patterns
        patterns = self._extract_patterns(query, response)
        for keyword, pattern in patterns.items():
            if keyword not in self.long_term:
                self.long_term[keyword] = []
            self.long_term[keyword].append(pattern)

    def get_context_for_query(self, query: str) -> str:
        """Retrieve only relevant context for query."""

        context_parts = []

        # Always include working memory
        context_parts.append(self.working_memory)

        # Add relevant short-term memories
        relevant_short_term = [
            mem for mem in self.short_term
            if self._is_relevant(mem, query)
        ]
        context_parts.extend(relevant_short_term[-3:])  # Last 3 relevant

        # Add relevant long-term patterns
        keywords = self._extract_keywords(query)
        for keyword in keywords:
            if keyword in self.long_term:
                context_parts.extend(self.long_term[keyword][:2])  # Top 2 patterns

        return self._format_context(context_parts)
```

---

## Rate Limiting Strategy

### The Challenge

**Groq Free Tier Limits (Critical):**
- llama-3.1-8b-instant: 30 RPM, 14,400 RPD, 6K TPM
- llama-3.3-70b-versatile: 30 RPM, **1,000 RPD** (MUCH LOWER!)

**OpenRouter Free Tier:**
- All free models: 20 RPM
- Daily token limits: 5B-19B depending on model

### Smart Rate Limiter Implementation

See [src/utils/rate_limiter.py](c:\Users\krish\Downloads\Supply_Chain_POC\src\utils\rate_limiter.py)

**Key Features:**

**1. Request Spacing**
```python
# Don't burst all 30 requests at once
spacing_seconds = 60 / rpm_limit  # 2 seconds for 30 RPM

# Wait between requests
if time_since_last_request < spacing_seconds:
    time.sleep(spacing_seconds - time_since_last_request)
```

**2. Token Tracking**
```python
# Track tokens per minute
if groq_tokens_this_minute + estimated_tokens > 6000:
    # Wait for minute to reset
    time.sleep(60 - time_elapsed_this_minute)
    groq_tokens_this_minute = 0
```

**3. Daily Budget Tracking**
```python
# Warn at 90% of daily limit
if daily_requests >= daily_limit * 0.9:
    logger.warning("Approaching daily limit")

# Failover at 100%
if daily_requests >= daily_limit:
    switch_to_openrouter()
```

**4. Exponential Backoff on 429**
```python
# Retry logic
for retry in range(max_retries):
    try:
        response = api_call()
        break
    except RateLimitError as e:
        wait_time = 2 ** retry  # 2s, 4s, 8s
        if 'retry-after' in e.headers:
            wait_time = int(e.headers['retry-after'])
        time.sleep(wait_time)
```

**5. Provider Failover**
```python
# Groq -> OpenRouter failover
if groq_70b_requests >= 1000:  # Daily limit
    logger.warning("Groq 70B exhausted. Switching to OpenRouter")
    switch_provider('openrouter')
    use_model('deepseek/deepseek-r1t-chimera:free')
```

### Model Selection Strategy

```yaml
# Optimized for free tier limits

Primary (Groq):
  - Supervisor/Routing: llama-3.1-8b-instant (14.4K RPD limit)
  - Specialists: llama-3.3-70b-versatile (1K RPD limit - use sparingly!)
  - Synthesis: llama-3.3-70b-versatile

Fallback (OpenRouter):
  - All roles: deepseek/deepseek-r1t-chimera:free (19.5B tokens/day)
  - Judge: allenai/olmo-3.1-32b-think:free (5.3B tokens/day)
```

**Usage Pattern:**
- Use 8B model for routing, categorization (lightweight tasks)
- Use 70B model ONLY for specialist analysis (heavy reasoning)
- Monitor 70B usage closely (1K RPD is ~41 requests/hour)
- Switch to OpenRouter if hitting limits

### Integration with LLM Engine

See [src/llm_engine.py:96-192](c:\Users\krish\Downloads\Supply_Chain_POC\src\llm_engine.py#L96-L192)

```python
def invoke(self, prompt: str, system_prompt: Optional[str] = None) -> str:
    request_id = str(uuid.uuid4())
    estimated_tokens = self._count_tokens(prompt)

    for attempt in range(max_retries):
        try:
            # Pre-request: Wait if needed
            self.rate_limiter.wait_if_needed(
                self.provider,
                self.model_name,
                estimated_tokens
            )

            # Make API call
            response = self.llm.invoke(messages)

            # Success
            self.rate_limiter.clear_retry_count(request_id)
            return response.content

        except RateLimitExceeded as e:
            if e.should_failover:
                self._switch_to_openrouter()
                continue

        except Exception as e:
            if '429' in str(e):
                # Let rate limiter handle backoff
                should_retry = self.rate_limiter.handle_429_error(
                    self.provider,
                    request_id,
                    retry_after=self._parse_retry_after(e)
                )
                if should_retry:
                    continue
                else:
                    # Failover to OpenRouter
                    self._switch_to_openrouter()
                    continue
            raise
```

---

## Evaluation & Guardrails

### Per-Node Validation

Each node has pre-checks and post-checks:

```python
def specialist_node_with_validation(state: AgentState) -> AgentState:
    """Specialist node with guardrails."""

    # PRE-CHECK: Input validation
    if not validate_input(state):
        state['validation_flags']['specialist'] = False
        return state

    # EXECUTE: LLM call
    llm_engine = LLMEngine(role='specialists')
    response = llm_engine.invoke_with_json(prompt)

    # POST-CHECK: Output validation
    if not validate_output(response):
        # Retry logic
        state['retry_counts']['specialist'] = state.get('retry_counts', {}).get('specialist', 0) + 1

        if state['retry_counts']['specialist'] < 3:
            # Retry with stricter prompt
            response = llm_engine.invoke_with_json(stricter_prompt)
        else:
            # Fallback response
            response = generate_fallback_response(state)

    state['specialist_report'] = response
    state['validation_flags']['specialist'] = True

    return state
```

### Success Criteria Per Module

See [config.yaml:77-87](c:\Users\krish\Downloads\Supply_Chain_POC\config\config.yaml#L77-L87):

```yaml
success_criteria:
  business:
    min_risk_identification_rate: 0.95
    max_response_time_seconds: 30
    require_actionable_recommendations: true

  technical:
    min_article_precision: 0.90
    min_risk_categorization_accuracy: 0.85
    min_llm_format_compliance: 0.95
```

**Business Metrics:**
- Risk identification rate: Did we catch 95%+ of actual risks?
- Response time: Under 30 seconds?
- Recommendations: Are they actionable?

**Technical Metrics:**
- Article precision: Are retrieved articles relevant?
- Categorization accuracy: Correct risk categories?
- Format compliance: Valid JSON outputs?

### Guardrails Configuration

See [config.yaml:70-75](c:\Users\krish\Downloads\Supply_Chain_POC\config\config.yaml#L70-L75):

```yaml
guardrails:
  max_retries: 3
  enable_format_validation: true
  enable_content_validation: true
  fallback_on_failure: true
```

**Retry Loop Example:**
```python
for attempt in range(3):
    response = llm_engine.invoke(prompt)

    # Format validation
    if not is_valid_json(response):
        prompt = make_stricter_json_prompt(prompt, attempt)
        continue

    # Content validation
    if not has_required_fields(response):
        prompt = add_required_fields_reminder(prompt, attempt)
        continue

    # Success
    return response

# Fallback after 3 failures
return generate_safe_fallback()
```

---

## Human-in-the-Loop

### Development Mode

See [config.yaml:60-68](c:\Users\krish\Downloads\Supply_Chain_POC\config\config.yaml#L60-L68):

```yaml
hitl:
  enabled: false  # Set to true for development mode
  interrupt_nodes:
    - logistics_specialist
    - manufacturing_specialist
    - compliance_specialist
    - cybersecurity_specialist
    - synthesis
```

### Implementation

```python
from langgraph.checkpoint.sqlite import SqliteSaver

def create_graph_with_hitl(hitl_enabled: bool = False):
    """Create graph with optional HITL interrupts."""

    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("logistics_specialist", logistics_node)
    workflow.add_node("synthesis", synthesis_node)
    # ... other nodes

    # Add interrupts if HITL enabled
    if hitl_enabled:
        workflow.interrupt_before("logistics_specialist")
        workflow.interrupt_before("manufacturing_specialist")
        workflow.interrupt_before("synthesis")

    # Compile with checkpointer for resuming
    checkpointer = SqliteSaver.from_conn_string("checkpoints.db")
    app = workflow.compile(checkpointer=checkpointer)

    return app
```

**Usage in Development:**
```python
# Development mode
app = create_graph_with_hitl(hitl_enabled=True)

# Run until first interrupt
result = app.invoke(initial_state, config={"thread_id": "dev-123"})

# User reviews specialist output
print("Specialist Output:", result['logistics_report'])

# Options:
# 1. Approve and continue
app.resume(config={"thread_id": "dev-123"})

# 2. Edit and continue
result['logistics_report'] = user_edited_version
app.update_state(result, config={"thread_id": "dev-123"})
app.resume(config={"thread_id": "dev-123"})

# 3. Reject and retry
app.retry(config={"thread_id": "dev-123"})
```

**Production Mode:**
```python
# Production - no interrupts
app = create_graph_with_hitl(hitl_enabled=False)

# Run end-to-end
result = app.invoke(initial_state)
```

---

## Metrics & Monitoring

### Separate Business and Technical Metrics

**Why?**
- Business metrics: Show stakeholders if system meets requirements
- Technical metrics: Help engineers debug where problems occur

### Business Metrics

```python
class BusinessMetrics:
    """Metrics that matter to stakeholders."""

    def __init__(self):
        self.metrics = {
            'total_queries': 0,
            'risks_identified': 0,
            'response_times': [],
            'user_satisfaction': []
        }

    def track_query(self, query: str, result: Dict, duration: float):
        """Track business-level metrics."""

        self.metrics['total_queries'] += 1
        self.metrics['risks_identified'] += len(result.get('risk_categories', {}))
        self.metrics['response_times'].append(duration)

        # Calculate derived metrics
        avg_response_time = mean(self.metrics['response_times'])
        avg_risks_per_query = self.metrics['risks_identified'] / self.metrics['total_queries']

        return {
            'avg_response_time': avg_response_time,
            'avg_risks_per_query': avg_risks_per_query,
            'p95_response_time': percentile(self.metrics['response_times'], 95)
        }
```

### Technical Metrics

```python
class TechnicalMetrics:
    """Metrics for debugging and optimization."""

    def __init__(self):
        self.metrics = {
            'llm_calls': {'total': 0, 'by_role': {}},
            'token_usage': {'input': 0, 'output': 0},
            'validation_failures': {},
            'retry_counts': {},
            'rate_limit_hits': 0,
            'failovers': 0
        }

    def track_llm_call(self, role: str, tokens: Dict):
        """Track technical LLM metrics."""

        self.metrics['llm_calls']['total'] += 1
        self.metrics['llm_calls']['by_role'][role] = \
            self.metrics['llm_calls']['by_role'].get(role, 0) + 1

        self.metrics['token_usage']['input'] += tokens['input']
        self.metrics['token_usage']['output'] += tokens['output']

    def track_validation_failure(self, node: str):
        """Track where validations fail - guides debugging."""

        self.metrics['validation_failures'][node] = \
            self.metrics['validation_failures'].get(node, 0) + 1

    def get_bottlenecks(self) -> List[str]:
        """Identify which nodes are failing most."""

        failures = self.metrics['validation_failures']
        sorted_failures = sorted(failures.items(), key=lambda x: x[1], reverse=True)

        return [node for node, count in sorted_failures[:3]]
```

### Logging Strategy

```python
import logging

# Configure logging per node
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/supply_chain_risk.log'),
        logging.StreamHandler()
    ]
)

# Per-node loggers
logger_news = logging.getLogger('news_retrieval')
logger_specialist = logging.getLogger('specialists.logistics')
logger_llm = logging.getLogger('llm_engine')

# Log critical events
logger_llm.info(f"LLM call: {role}, tokens: {tokens}, duration: {duration}s")
logger_specialist.warning(f"Validation failed for specialist report, retry {retry_count}/3")
```

---

## Implementation Details

### Project Structure

```
Supply_Chain_POC/
├── config/
│   ├── config.yaml           # Main configuration
│   ├── models.yaml           # LLM model configs (Groq, OpenRouter only)
│   ├── prompts.py            # System prompts per agent
│   └── risk_categories.py    # Domain knowledge
├── src/
│   ├── graph/
│   │   ├── state.py          # AgentState schema
│   │   ├── nodes.py          # All node definitions
│   │   ├── routing.py        # Conditional routing logic
│   │   └── graph.py          # Graph assembly
│   ├── agents/
│   │   ├── supervisor.py     # Supervisor logic
│   │   ├── specialists.py    # Specialist agents
│   │   └── synthesis.py      # Synthesis agent
│   ├── tools/
│   │   ├── news_api.py       # NewsAPI integration
│   │   └── validators.py     # Validation functions
│   ├── context/
│   │   ├── context_manager.py
│   │   └── memory.py
│   ├── evaluation/
│   │   ├── guardrails.py
│   │   └── validators.py
│   ├── metrics/
│   │   ├── business_metrics.py
│   │   └── technical_metrics.py
│   ├── utils/
│   │   ├── rate_limiter.py   # Smart rate limiting
│   │   └── logging_config.py
│   └── llm_engine.py         # LLM abstraction layer
├── main.py                   # Entry point
├── requirements.txt
└── .env.example
```

### Key Configuration Files

**models.yaml** - Groq and OpenRouter only:
```yaml
llm_providers:
  default: groq
  fallback: openrouter

models:
  groq:
    routing:
      model: llama-3.1-8b-instant
      temperature: 0.3
    analysis:
      model: llama-3.3-70b-versatile
      temperature: 0.7

  openrouter:
    routing:
      model: tngtech/tng-r1t-chimera:free
      temperature: 0.3
    analysis:
      model: deepseek/deepseek-r1t-chimera:free
      temperature: 0.7
```

### Running the System

**Development Mode (with HITL):**
```bash
# Set HITL enabled in config.yaml
python main.py --mode dev --query "semiconductor shortage"

# System will pause at each interrupt point for approval
```

**Production Mode:**
```bash
# Set HITL disabled in config.yaml
python main.py --query "semiconductor shortage"

# Runs end-to-end automatically
```

**Monitoring:**
```bash
# View metrics
python -c "from src.llm_engine import LLMEngine; \
           engine = LLMEngine('supervisor'); \
           print(engine.get_rate_limit_stats())"

# Output:
# {
#   'groq_8b': {'requests': 145, 'limit': 14400, 'remaining': 14255},
#   'groq_70b': {'requests': 23, 'limit': 1000, 'remaining': 977},
#   'failover_active': False
# }
```

---

## Summary of Key Decisions

1. **LangGraph over manual orchestration** - Built-in state management, HITL support
2. **Hierarchical supervisor pattern** - Controlled routing, not pure ReAct
3. **Tools as graph nodes** - Explicit control, easier testing
4. **Context engineering** - Curated context, 3-tier memory, article filtering
5. **Smart rate limiting** - Request spacing, token tracking, exponential backoff, failover
6. **Per-node validation** - Guardrails at each step, not just end-to-end
7. **Separate metrics** - Business metrics for stakeholders, technical metrics for debugging
8. **Model swapping** - Config-driven, no code changes needed
9. **Free tier only** - Groq + OpenRouter, no paid APIs
10. **HITL for development** - Human approval during prompt engineering phase

---

## References

- LangGraph Documentation: https://langchain-ai.github.io/langgraph/
- Groq API Limits: https://console.groq.com/docs/rate-limits
- OpenRouter Free Models: https://openrouter.ai/models?free=true
- Project README: [README.md](c:\Users\krish\Downloads\Supply_Chain_POC\README.md)
- Quickstart Guide: [QUICKSTART.md](c:\Users\krish\Downloads\Supply_Chain_POC\QUICKSTART.md)
