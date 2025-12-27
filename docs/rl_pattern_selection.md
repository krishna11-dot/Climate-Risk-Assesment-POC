# RL Pattern Selection - Deep Dive

## Why Q-Learning Instead of Prompts?

### The Problem with Prompt-Based Pattern Selection

You could ask an LLM to decide which patterns to use:

```python
# Prompt-based approach (NOT used)
prompt = f"""
Given this query: "{query}"
Should I enable Reflection and Chain-of-Thought?
Consider query complexity and cost.
"""
decision = llm.invoke(prompt)
```

**Limitations:**
1. **No learning** - Makes same mistakes repeatedly
2. **Token cost** - Every decision requires an LLM call
3. **Inconsistent** - Same query might get different answers
4. **Hard to optimize** - Cannot improve from feedback

### Why Q-Learning?

Q-Learning **learns** from outcomes without additional LLM calls.

**Benefits:**
- **Learns from mistakes** - Gets smarter over time
- **Zero inference cost** - Just table lookup (no LLM call)
- **Consistent** - Same state = same action (after learning)
- **Measurable improvement** - Q-values show learning progress

---

## Q-Learning Algorithm Explained

### What is Q-Learning?

Q-Learning is **value-based reinforcement learning**:

- **Q** = "Quality" score for (state, action) pairs
- **State** = Current situation (query complexity, risks, etc.)
- **Action** = Which patterns to enable
- **Reward** = How good was the outcome?

### The Q-Table Structure

```json
{
  "q_table": {
    "(0, 0, 1, 0)": {
      "(True, True)": 0.45,   // Both patterns: Overkill for simple query
      "(False, False)": 0.82  // Skip both: Best for simple query!
    },
    "(3, 2, 3, 2)": {
      "(True, True)": 0.91,   // Both patterns: Excellent for complex query!
      "(False, False)": 0.43  // Skip both: Poor quality
    }
  }
}
```

### Learning Process

**1. Extract State Features**
```python
state = (
    query_words_bucket,  # 0-5: discretized query length
    high_risk_bucket,    # 0-4: number of HIGH severity risks
    article_bucket,      # 0-4: article count / 5
    risk_type_bucket     # 0-4: number of risk categories
)
```

**2. Select Action (Epsilon-Greedy)**
```python
epsilon = 0.2  # 20% exploration

if random.random() < epsilon:
    action = random_choice()  # EXPLORE
else:
    action = argmax(q_table[state])  # EXPLOIT
```

**3. Calculate Reward**
```python
# Quality (60%) + Efficiency (40%)
reward = 0.6 * quality + 0.4 * token_efficiency
```

**4. Update Q-Value**
```python
learning_rate = 0.1
new_q = current_q + learning_rate * (reward - current_q)
```

---

## Limitations and Nuances

### 1. Learning Curve (Cold Start Problem)

**Issue:** Needs 50-200 queries to learn effective policies

**Why:**
- Initial Q-values start at 0.5 (random guess)
- Exploration phase tries random actions
- Takes time to visit all state-action pairs

**Impact:**
```
Query #1:   Random (exploration) - might be bad
Query #50:  Starting to learn patterns
Query #200: Near-optimal policy
```

**Mitigation:**
- Start with sensible defaults (Q=0.5)
- Could pre-train on synthetic queries (future work)

### 2. State Discretization (Precision Loss)

**Issue:** Continuous features discretized into buckets

**Why:**
- Query length: 1-100 words → 6 buckets
- Prevents state space explosion (would need 200k+ states)

**Problem:**
```python
# These are treated as IDENTICAL:
"chip shortage" (2 words) → bucket 0
"port delay" (2 words) → bucket 0
# But might need different patterns!
```

**Trade-off:**
- Fine-grained: Better precision, but needs 1M+ queries to learn
- Coarse-grained: Lose precision, but learns in 1k queries
- **Chose coarse for practicality**

### 3. Independence Assumption

**Issue:** Assumes Reflection and CoT are independent

**Reality:**
- Reflection builds on CoT reasoning
- CoT provides structure for Reflection to critique
- They work BETTER together than alone

**Why not model interaction?**
- Would need complex RL (Deep Q-Networks)
- Q-Learning is simple, interpretable, and "good enough"

### 4. Distribution Sensitivity

**Issue:** Performance depends on query distribution

**Example:**
```python
# Training: All logistics queries
# Learns: Skip Compliance patterns

# Test: Cybersecurity query
# Problem: Might incorrectly skip Compliance!
```

**Mitigation:**
- Train on diverse query distribution
- Monitor Q-table coverage

### 5. Reward Function Design (Hard!)

**Issue:** Reward must balance quality vs cost

**Current:**
```python
reward = 0.6 * quality + 0.4 * token_efficiency
```

**Why 60/40?**
- 90/10: Always uses all patterns (expensive)
- 10/90: Never uses patterns (low quality)
- 60/40 is empirical guess (**might not be optimal!**)

**Limitation:**
- No ground truth for "quality"
- Uses proxy metrics (confidence, finding count)
- Confidence can be overconfident

---

## When NOT to Use RL

### 1. Low Query Volume
```
Queries/week: 10   → Learns in 5-20 weeks (too slow)
Queries/week: 1000 → Learns in 1-2 days (great!)
```

### 2. Critical Analyses
- Early queries use random exploration
- Risk of poor analysis for high-stakes decisions

### 3. Rapidly Changing Requirements
- Q-table becomes outdated when reward function changes
- Must re-learn from scratch

---

## Comparison with Alternatives

| Approach | Pros | Cons |
|----------|------|------|
| **Hard-coded rules** | Fast, deterministic | Brittle, no adaptation |
| **Prompt-based** | Flexible, uses LLM | Token cost, inconsistent, no learning |
| **Q-Learning (RL)** | Learns, zero cost, consistent | Slow initial learning, needs data |

---

## Summary

**What:** Q-Learning for pattern selection
**Why:** Learns from outcomes, zero inference cost
**How:** Epsilon-greedy + Q-value updates + reward feedback

**Limitations:**
1. Learning curve: 50-200 queries to converge
2. Discretization: Loses precision
3. Independence: Assumes patterns don't interact
4. Distribution: Sensitive to training queries
5. Reward design: Hard to define "quality"

**When to use:** High query volume, non-critical analyses
**When NOT to use:** Low volume, critical decisions

**Alternatives:** Hard-coded rules, prompts, contextual bandits, Deep Q-Networks
