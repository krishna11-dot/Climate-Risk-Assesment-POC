# Multi-Agent Architecture - Limitations and Nuances

## Why Multi-Agent Instead of Single LLM?

### The Problem with Single-Agent Approach

```python
# Single LLM approach (NOT used)
prompt = f"""
Analyze supply chain risks for: {query}

News articles: {articles}

Provide:
1. Logistics analysis
2. Manufacturing analysis
3. Compliance analysis
4. Cybersecurity analysis
5. Executive summary
"""
result = llm.invoke(prompt)
```

**Limitations:**
1. **Generic analysis** - No domain expertise depth
2. **Token overload** - 20 articles × 4 domains = 30k+ tokens
3. **Sequential** - Can't parallelize different analyses
4. **Quality degradation** - "Jack of all trades, master of none"

### Why Multi-Agent?

**Benefits:**
- **Specialized expertise** - Each agent has domain-specific prompts
- **Parallel execution** - All 4 agents run simultaneously
- **Context scoping** - Each agent sees only relevant articles (3 max)
- **Modular** - Add/remove specialists independently

---

## Architecture Overview

```
News → Risk Categorization → Supervisor → [Specialists] → Synthesis
                              (Routing)     (Parallel)
```

### Components

**1. Supervisor (Rule-Based Routing)**
```python
# NOT an LLM - just logic
if high_risk_count >= 3:
    specialists = ["all 4"]
elif high_risk_count >= 1:
    specialists = ["subset based on risk types"]
else:
    specialists = ["logistics only"]
```

**2. Specialists (LLM Agents)**
- Logistics: Supply chain disruptions, transportation
- Manufacturing: Production issues, facility incidents
- Compliance: Regulatory, legal, environmental
- Cybersecurity: Data breaches, attacks

**3. Synthesis (LLM Orchestrator)**
- Combines specialist reports
- Applies Chain-of-Thought (optional)
- Applies Reflection (optional)

---

## Limitations and Hard-Coded Elements

### 1. Supervisor is Rule-Based (NOT LLM)

**Why Rule-Based?**
```python
# src/graph/routing.py
def supervisor_routing(risk_summary):
    high_risks = risk_summary['by_severity']['high']

    if high_risks >= 3:
        return ["all"]  # All 4 specialists
    elif high_risks >= 1:
        return ["subset"]  # Based on risk categories
    else:
        return ["minimal"]  # Logistics only
```

**Limitations:**
1. **Brittle** - Fixed thresholds (3, 1)
2. **No learning** - Can't adapt rules from outcomes
3. **Simple logic** - Doesn't consider article content, just counts

**Why NOT use LLM supervisor?**
- **Cost:** Extra LLM call for every query
- **Latency:** Adds 2-3 seconds
- **Consistency:** Rules are deterministic
- **Debuggability:** Easy to trace decisions

**Alternative (not implemented):**
```python
# LLM-based supervisor
prompt = f"""
Given risks: {risk_summary}
Which specialists should analyze this?
Options: logistics, manufacturing, compliance, cybersecurity
"""
specialists = llm.invoke(prompt)  # Flexible but costly
```

### 2. Specialist Assignment is Hard-Coded

**Current Mapping:**
```python
# config/risk_categories.py
RISK_CATEGORIES = {
    'facility_incident': {
        'severity': 'high',
        'specialists': ['manufacturing']  # HARD-CODED
    },
    'cybersecurity': {
        'severity': 'high',
        'specialists': ['cybersecurity']  # HARD-CODED
    },
    # ...
}
```

**Problem:**
- Cybersecurity incident at **port** → Should also route to **Logistics**!
- Current: Only routes to Cybersecurity specialist

**Why hard-coded?**
- Simple to implement
- Fast (no LLM call)
- Works for 80% of cases

**Better alternative (future):**
```python
# LLM-based routing
prompt = f"""
Risk type: {risk_type}
Article: {article_summary}
Which specialists are relevant?
"""
specialists = llm.invoke(prompt)  # More flexible
```

### 3. Context Scoping is Simplistic

**Current Approach:**
```python
# src/context/manager.py
def get_specialist_context(articles, specialist_type):
    # Rank articles by keyword overlap
    relevant = rank_by_keywords(articles, specialist_keywords)
    return relevant[:3]  # Top 3 only
```

**Limitations:**
1. **Keyword matching** - Misses semantic relevance
2. **Fixed limit (3)** - Not adaptive to article importance
3. **No cross-specialist context** - Logistics doesn't see cybersecurity articles

**Example failure:**
```
Query: "ransomware attack disrupts port operations"

Articles:
1. "Port congestion worsens" (keywords: port) → Logistics gets this ✓
2. "Ransomware hits supply chain" (keywords: ransomware) → Cybersecurity gets this ✓

Problem: Logistics doesn't see article #2 (ransomware context)
Result: Logistics analysis misses cyber impact on operations
```

**Better approach (not implemented):**
```python
# Embedding-based relevance
embeddings = get_embeddings(articles)
specialist_embedding = get_embedding(specialist_description)
scores = cosine_similarity(embeddings, specialist_embedding)
top_articles = articles[argsort(scores)[-5:]]  # Top 5, not 3
```

### 4. No Communication Between Specialists

**Current:**
- All specialists run in parallel
- No information sharing
- Each only sees their own context

**Problem:**
```
Logistics finds: "Port strike starting next week"
Manufacturing finds: "Factory needs parts from that port"

Neither specialist knows about the other's finding!
Synthesis has to connect dots, but might miss it.
```

**Why no communication?**
- Complexity: Multi-round agent communication is hard
- Latency: Sequential rounds add 10-20 seconds
- Debugging: Hard to trace which agent said what

**Better approach (not implemented):**
```python
# Round 1: Initial analysis
logistics_report = logistics_agent.analyze()
manufacturing_report = manufacturing_agent.analyze()

# Round 2: Cross-specialist review
logistics_final = logistics_agent.refine(
    own_report=logistics_report,
    other_reports=[manufacturing_report]
)
```

### 5. Specialist Redundancy

**Problem:**
```python
# All 4 specialists have near-identical code
class LogisticsSpecialist(BaseAgent):
    def analyze(self, state):
        # Same structure as Manufacturing, Compliance, Cybersecurity
        # Only difference: prompts
        
```

**Why redundant?**
- Started as proof-of-concept
- Easier to understand/modify independently
- Future: Domain-specific logic could diverge

**Refactoring (future):**
```python
class GenericSpecialist(BaseAgent):
    def __init__(self, domain_config):
        self.prompt_template = domain_config['prompt']
        self.keywords = domain_config['keywords']
        self.focus_areas = domain_config['focus']
```

---

## Why This Architecture?

### Design Principles

**1. Explainability > Black Box**
- Rule-based supervisor: Easy to debug
- Separate specialists: Clear which agent produced what
- No hidden agent-to-agent communication

**2. Speed > Perfect Accuracy**
- Parallel execution: 4 agents in ~10 seconds
- Sequential with communication: 30-40 seconds
- Chose speed (good enough accuracy)

**3. Modularity > Monolith**
- Easy to add 5th specialist (e.g., Financial Risk)
- Easy to swap LLM providers per specialist
- Easy to A/B test specialist prompts

**4. Cost-Effectiveness**
- Skip specialists when not needed (supervisor routing)
- Context scoping reduces tokens (3 articles, not 20)
- Avoids expensive LLM-based routing

---

## When Multi-Agent is NOT the Best Choice

### 1. Simple Queries
```
Query: "chip shortage"
Risk: 1 supply issue (medium severity)

Multi-agent overhead:
- Supervisor routing: 100ms
- Logistics specialist: 5s
- Synthesis: 3s
Total: 8s

Single-agent approach:
- One LLM call: 4s
Total: 4s

Multi-agent is SLOWER here!
```

### 2. Highly Interconnected Risks

```
Query: "earthquake hits chip factory, disrupts global supply"

Needs:
- Manufacturing (factory damage)
- Logistics (shipping disruption)
- Compliance (environmental impact)
- Cybersecurity (potential opportunistic attacks)

Problem: All specialists need ALL context, no parallelization benefit!
```

### 3. Novel Risk Types

```
Query: "climate change impact on coffee supply chain"

Problem: No specialist for climate/agriculture!
Workaround: Compliance specialist handles environmental (suboptimal)
```

---

## Comparison with Alternatives

| Approach | Pros | Cons | Best For |
|----------|------|------|----------|
| **Single LLM** | Simple, holistic view | Generic, slow on complex queries | Simple analyses |
| **Multi-Agent (ours)** | Specialized, parallel, modular | Coordination overhead, no cross-talk | Diverse risk types |
| **Hierarchical LLM** | Adaptive routing, learns | Expensive, complex, hard to debug | Unlimited budget |
| **Mixture of Experts** | Automated specialization | Needs training, black box | Large-scale production |

---

## Summary

**What:** 4 specialized LLM agents with rule-based supervisor

**Why:**
- Domain expertise depth
- Parallel execution speed
- Modular architecture
- Cost-effective context scoping

**Hard-Coded Elements:**
1. Supervisor routing thresholds (3 high risks = all agents)
2. Risk-to-specialist mapping (cybersecurity risk → cybersecurity agent)
3. Context selection (keyword matching, top 3 articles)
4. No inter-agent communication
5. Specialist code redundancy

**Limitations:**
1. Rule-based supervisor is brittle
2. Specialists don't share information
3. Context scoping misses semantic relevance
4. Overhead for simple queries
5. Fixed specialist set (4 domains only)

**When to use:** Diverse risk types, parallel analysis needed
**When NOT to use:** Simple queries, highly interconnected risks

**Future improvements:**
- LLM-based adaptive routing
- Embedding-based context selection
- Multi-round agent communication
- Dynamic specialist instantiation
