# Agentic Patterns - Chain-of-Thought & Reflection

## Why Use Prompts for Reasoning Patterns?

### The Core Question

"Why not hard-code the reasoning logic instead of using prompts?"

**Answer:** LLMs are **black boxes** - we can't directly access their reasoning process.

**Prompts are the interface:**
```python
# Can't do this (no access to model internals):
model.enable_step_by_step_reasoning = True

# Must do this (via prompts):
prompt = "Think step by step before answering..."
```

---

## Chain-of-Thought (CoT) Pattern

### What is CoT?

**Definition:** Prompting the LLM to show its reasoning steps before final answer.

**Implementation:**
```python
# Without CoT
prompt = f"""
Analyze these risks: {risks}
Provide recommendations.
"""
result = llm.invoke(prompt)
# → Jumps directly to answer (might miss nuances)

# With CoT
prompt = f"""
Analyze these risks: {risks}

Think step-by-step:
1. What are the critical findings?
2. What are immediate vs long-term impacts?
3. Who is affected?
4. What actions should be taken?
5. What are the priorities?
6. What assumptions did you make?

Then provide recommendations.
"""
result = llm.invoke(prompt)
# → Shows reasoning, catches inconsistencies
```

### Why CoT Works

**LLM Behavior:**
- LLMs generate tokens sequentially (left-to-right)
- Earlier tokens influence later tokens
- Forcing intermediate steps = better final answer

**Analogy:**
```
Without CoT: "What's 347 × 29?" → "10063" (might be wrong)
With CoT: "347 × 29 = 347 × 30 - 347 = 10410 - 347 = 10063" (verifiable)
```

### Limitations of CoT

#### 1. Not Always Necessary

**Problem:** Adds 30-40% more tokens for simple queries

```python
Query: "chip shortage"
Articles: 5 simple supply chain disruption articles

Without CoT: 2000 tokens, good analysis
With CoT: 2800 tokens, same quality

Waste: 800 tokens (40% overhead) for NO benefit
```

**When CoT helps:**
- Complex queries (multi-domain risks)
- Conflicting information in articles
- Novel risk types

**When CoT hurts:**
- Simple queries
- Straightforward recommendations
- Low information density

#### 2. CoT ≠ Correct Reasoning

**Problem:** LLM can generate plausible but wrong reasoning

```python
# CoT output
"Step 1: Port congestion in LA affects chip imports
 Step 2: Apple manufactures chips in LA ports  ← WRONG!
 Step 3: Therefore Apple production will halt
 Recommendation: Diversify away from LA manufacturing"  ← Based on false premise!
```

**LLM hallucination in CoT:**
- Sounds confident
- Logically structured
- Completely fabricated

**Mitigation (partial):**
- Reflection pattern (self-critique)
- Validation guardrails
- Human review

#### 3. Hard-Coded Step Structure

**Current Implementation:**
```python
# config/prompts.py
cot_prompt = """
Think step-by-step:
1. Critical findings
2. Impact assessment
3. Stakeholder analysis
4. Recommended actions
5. Prioritization
6. Assumptions
"""
```

**Limitations:**
- Fixed 6 steps (not adaptive)
- Same structure for all queries
- Might skip important steps or force irrelevant ones

**Example failure:**
```
Query: "factory fire"
CoT forces: "Step 3: Stakeholder analysis"
Reality: Stakeholders obvious (factory owner, employees)
Result: Wasted tokens on trivial step
```

**Better (not implemented):**
```python
# Adaptive CoT
prompt = f"""
Think step-by-step to analyze: {query}
Determine which reasoning steps are necessary.
Only include relevant steps.
"""
```

#### 4. No Guarantee of Following Structure

**Problem:** LLM might ignore CoT instructions

```python
Prompt: "Think step-by-step: 1. X, 2. Y, 3. Z"

LLM output (sometimes):
"The main risk is chip shortage. Companies should diversify."
← Ignored the step-by-step instruction!
```

**Frequency:** ~5-10% of queries (depends on model, temperature)

**Mitigation:**
- Output validation (check for "Step" keywords)
- Retry with stronger prompts
- Model fine-tuning (expensive)

---

## Reflection Pattern

### What is Reflection?

**Definition:** LLM critiques its own output and revises.

**Implementation:**
```python
# Step 1: Initial analysis
initial_prompt = f"Analyze: {data}"
draft = llm.invoke(initial_prompt)

# Step 2: Self-critique
reflection_prompt = f"""
Review this analysis:
{draft}

Critique:
- What assumptions might be wrong?
- What did I miss?
- Are recommendations specific enough?
- Is prioritization clear?

Provide improved analysis.
"""
final = llm.invoke(reflection_prompt)
```

### Why Reflection Works

**Mechanism:**
- Forces LLM to "see" its output as input
- Activates different attention patterns
- Catches contradictions/omissions

**Example:**
```
Draft: "Apple should diversify chip suppliers to avoid shortages."

Reflection prompt: "Is this specific enough?"

Revised: "Apple should:
1. Establish contracts with Samsung and TSMC (not just one vendor)
2. Invest in chip inventory buffer (3-month supply)
3. Timeline: Contracts within 6 months"

← More actionable!
```

### Limitations of Reflection

#### 1. Doubles Token Cost

**Problem:** Reflection requires 2 LLM calls

```
Initial analysis: 3000 tokens
Reflection: 3500 tokens (includes draft + critique)
Total: 6500 tokens

Without reflection: 3000 tokens

Overhead: 117% increase!
```

**When worth it:**
- High-stakes decisions
- Complex analyses with many assumptions
- Novel situations requiring careful reasoning

**When NOT worth it:**
- Simple queries
- Routine analyses
- Token budget constraints

#### 2. Over-Correction Bias

**Problem:** LLM sometimes "fixes" things that weren't broken

```python
Draft (correct):
"Port congestion expected to clear in 2-3 weeks based on historical patterns."

Reflection (overcorrected):
"Port congestion timeline is uncertain. Could be 1 week or 3 months."
← Now less useful!
```

**Why this happens:**
- Critique prompt emphasizes finding problems
- LLM assumes something must be wrong
- Adds hedge language ("might", "could", "uncertain")

**Mitigation:**
```python
# Better reflection prompt
reflection_prompt = f"""
Review this analysis: {draft}

Only suggest changes if there are clear errors or omissions.
If the analysis is already good, say "No changes needed."
"""
```

#### 3. Superficial Revisions

**Problem:** Reflection sometimes just rephrases without adding value

```python
Draft:
"Companies should diversify suppliers."

Reflection:
"Organizations should broaden their supplier base."

← Same content, different words (no improvement!)
```

**Frequency:** ~15-20% of reflections

**Why:**
- Draft was already good
- LLM feels pressure to change something
- No new information to incorporate

**Detection:**
```python
# Check if reflection added value
def reflection_improved(draft, final):
    draft_findings = count_specific_findings(draft)
    final_findings = count_specific_findings(final)

    return final_findings > draft_findings
```

#### 4. Assumes LLM Can Critique Itself

**Fundamental limitation:**

```
If LLM didn't know X in initial call...
...why would it know X in reflection call?
```

**Example:**
```python
Draft: "Apple manufactures chips in Taiwan"  ← WRONG (Apple designs, TSMC manufactures)

Reflection: "Confirmed: Apple manufactures chips in Taiwan"  ← Still wrong!
```

**Why reflection fails here:**
- LLM doesn't have external knowledge source
- Can't fact-check against ground truth
- Just reinforces its own misconceptions

**Better approach:**
```python
# External validation (not just self-reflection)
draft = llm.invoke(analysis_prompt)
facts = validate_against_knowledge_base(draft)  # External check
if facts['errors']:
    final = llm.invoke(f"Fix these errors: {facts['errors']}")
```

---

## Why Prompts Instead of Other Approaches?

### Alternative 1: Fine-Tuning Model

**What it is:**
```python
# Train model to always reason step-by-step
training_data = [
    (query, step_by_step_answer),
    ...
]
fine_tuned_model = train(base_model, training_data)
```

**Why NOT used:**
- **Cost:** $10k-$100k+ to fine-tune
- **Data:** Need 10k+ examples of step-by-step reasoning
- **Maintenance:** Must retrain when requirements change
- **Vendor lock-in:** Can't switch LLM providers easily

**When to use:** High-volume production (1M+ queries/month), stable requirements

### Alternative 2: Hard-Coded Reasoning Pipeline

**What it is:**
```python
# Pipeline approach
findings = extract_findings(articles)  # LLM call 1
impact = assess_impact(findings)       # LLM call 2
recommendations = generate_recs(impact)  # LLM call 3
```

**Why NOT used:**
- **Rigidity:** Can't adapt structure to query
- **Latency:** Sequential LLM calls (3× slower)
- **Complexity:** Hard to maintain multiple prompts

**When to use:** Highly structured tasks (forms, classifications)

### Alternative 3: Post-Hoc Parsing

**What it is:**
```python
# Get answer first, extract reasoning after
answer = llm.invoke("Analyze: {query}")
reasoning = llm.invoke(f"Explain why you said: {answer}")  # Reverse-engineering
```

**Why NOT used:**
- **Confabulation:** LLM invents reasoning to match answer
- **Inconsistent:** Different explanations each time
- **Not real-time:** Can't use reasoning to improve answer

---

## When Patterns Fail

### Chain-of-Thought Failures

**1. Query too simple**
```
Query: "chip shortage"
CoT overhead: 40% tokens
Benefit: 0%
```

**2. LLM ignores structure**
```
Prompt: "Think step-by-step: 1, 2, 3..."
Output: "The main issue is..."  ← Ignored
```

**3. Wrong steps for query type**
```
Query: "factory fire"  (urgent)
CoT step: "Long-term strategic implications..."  ← Irrelevant for emergency
```

### Reflection Failures

**1. Over-correction**
```
Draft: "2-3 week delay"  (specific)
Reflected: "Uncertain timeline"  (hedged, less useful)
```

**2. No new information**
```
Draft: Already comprehensive
Reflection: Just rephrased
Token cost: 2×
Value: 0
```

**3. Reinforces hallucinations**
```
Draft: False claim
Reflection: "Confirmed" false claim
Result: More confident wrongness
```

---

## Summary

### Chain-of-Thought

**What:** Prompt LLM to show reasoning steps
**Why:** Improves answer quality for complex queries
**How:** Hard-coded step structure in prompts

**Limitations:**
1. Not needed for simple queries (40% token waste)
2. Can contain wrong reasoning (hallucinations)
3. Hard-coded structure not adaptive
4. LLM sometimes ignores instructions

**When to use:** Complex queries, conflicting information
**When to skip:** Simple queries, clear-cut scenarios

### Reflection

**What:** LLM critiques and revises its output
**Why:** Catches errors and improves specificity
**How:** Two-stage prompting (draft → reflect → final)

**Limitations:**
1. Doubles token cost (2× LLM calls)
2. Over-correction bias (hedges good answers)
3. Superficial revisions (rephrasing, not improving)
4. Can't fact-check itself (no external knowledge)

**When to use:** High-stakes, complex, novel situations
**When to skip:** Simple queries, token constraints

### Why Prompts?

**Prompts are the ONLY interface to control LLM reasoning:**
- Can't access model internals
- Fine-tuning too expensive ($10k+)
- Hard-coded pipelines too rigid

**Trade-offs accepted:**
- Some token waste on simple queries (mitigated by RL selector)
- Some ignored instructions (mitigated by validation)
- Some superficial reflections (monitored via metrics)

**Future improvements:**
- Adaptive CoT (dynamic step selection)
- External validation (not just self-reflection)
- Pattern effectiveness metrics (auto-disable when not helping)
