# Supply Chain POC - Command Verification & Testing Guide

## ✅ Implementation Status

### 1. **Reflection Pattern** - ✅ ENABLED
- **Status**: Enabled by default in main.py (lines 156-167)
- **CLI Flags**: 
  - `--enable-reflection` (default: True)
  - `--disable-reflection` (to turn off)
- **How to verify**: Run with `--log-level DEBUG` and check for reflection steps in agent outputs

### 2. **Chain-of-Thought Pattern** - ✅ ENABLED
- **Status**: Enabled by default in main.py (lines 169-176)
- **CLI Flags**:
  - `--enable-cot` (default: True)
  - `--disable-cot` (to turn off)
- **How to verify**: Run with `--log-level DEBUG` and check for CoT reasoning in agent outputs

### 3. **NewsAPI Caching** - ✅ IMPLEMENTED
- **Status**: Fully implemented with 10-minute cache duration
- **Location**: `src/tools/news_retrieval.py`
- **Features**:
  - In-memory cache with MD5 key generation
  - 10-minute expiry (configurable via CACHE_DURATION_MINUTES)
  - Cache hit/miss logging
  - Cache statistics via `NewsRetrievalTool.get_cache_stats()`
  - Automatic expired entry cleanup
- **How to verify**: Run same query twice within 10 minutes - second run will show "Cache HIT"

### 4. **Human-in-the-Loop** - ✅ IMPLEMENTED
- **Status**: Available via `--dev` flag
- **Interrupts at**:
  - `logistics_specialist`
  - `manufacturing_specialist`
  - `compliance_specialist`
  - `cybersecurity_specialist`
  - `synthesis`
- **User options at each interrupt**:
  - `y` = Proceed with specialist
  - `n` = Abort entire workflow
  - `skip` = Skip this specialist, continue to next

---

## 📋 All Available Commands

### Basic Analysis (Production Mode)
```bash
# Simple query - auto-run everything
python main.py --query "semiconductor shortage impact"

# Real-world queries
python main.py --query "chinese semiconductor export controls"
python main.py --query "nvidia ai chip supply shortage"
python main.py --query "TSMC Taiwan earthquake factory"
python main.py --query "port congestion Los Angeles"
```

### Development Mode (Human-in-the-Loop)
```bash
# Enable HITL - you'll be prompted before each specialist
python main.py --query "port congestion" --dev

# HITL with specific query
python main.py --query "chinese semiconductor" --dev
python main.py --query "nvidia ai chips" --dev
```

### Save Results to File
```bash
# Save full JSON output
python main.py --query "factory fire" --output results.json
python main.py --query "chip shortage" --output data/chip_analysis.json
```

### Memory & Metrics
```bash
# View memory statistics
python main.py --memory-stats

# View metrics summary
python main.py --metrics
```

### Advanced Options
```bash
# Debug mode (verbose logging)
python main.py --query "chip shortage" --log-level DEBUG

# Disable reflection (testing)
python main.py --query "semiconductor" --disable-reflection

# Disable chain-of-thought (testing)
python main.py --query "semiconductor" --disable-cot

# Disable both patterns
python main.py --query "semiconductor" --disable-reflection --disable-cot

# All features enabled (default behavior)
python main.py --query "semiconductor" --dev --log-level DEBUG --output results.json
```

---

## 🧪 Verification Tests

### Test 1: Verify Caching Works
```bash
# First run - should show "Cache MISS"
python main.py --query "nvidia chips" --log-level INFO

# Second run within 10 minutes - should show "Cache HIT (saved API call)"
python main.py --query "nvidia chips" --log-level INFO
```

Expected output on second run:
```
Cache HIT for query: nvidia chips AND (supply chain OR logistics OR manufacturing) (saved API call)
```

### Test 2: Verify Reflection & CoT Enabled
```bash
python main.py --query "semiconductor" --log-level DEBUG
```

Expected output should include:
```
Reflection pattern: ENABLED
Chain-of-Thought pattern: ENABLED
```

### Test 3: Verify Human-in-the-Loop
```bash
python main.py --query "chip shortage" --dev
```

Expected interaction:
```
About to execute: logistics_specialist
Current state summary: 18 articles, 0 specialist reports

Proceed? (y/n/skip): 
```

### Test 4: End-to-End with Real Query
```bash
# Full featured test
python main.py \
  --query "chinese semiconductor manufacturing equipment restrictions" \
  --dev \
  --log-level DEBUG \
  --output test_results.json
```

---

## 📊 Sample Real-World Queries

### Semiconductor Industry
- `"chinese semiconductor export controls 2024"`
- `"nvidia ai chip supply shortage"`
- `"TSMC Arizona factory delays"`
- `"semiconductor equipment export ban China"`

### Logistics & Shipping
- `"port congestion Los Angeles Long Beach"`
- `"Suez Canal blockage shipping delays"`
- `"container ship shortage Pacific"`
- `"trucking shortage supply chain"`

### Manufacturing
- `"factory fire lithium battery"`
- `"automotive chip shortage production halt"`
- `"rare earth metals supply disruption"`
- `"Tesla Gigafactory supply chain"`

### Compliance & Geopolitics
- `"US CHIPS Act semiconductor subsidies"`
- `"export controls advanced semiconductors"`
- `"trade war impact supply chain"`
- `"sanctions supply chain disruption"`

---

## 🔍 What to Look For in Output

### 1. **Cache Logging** (if query repeated within 10 min)
```
[INFO] Cache HIT for query: <query> (saved API call)
[INFO] Returning cached result (age: 0:03:45) for query: <query>
```

### 2. **Reflection Pattern** (if enabled)
Look for specialist reports that include:
- Self-critique of initial analysis
- Improved recommendations
- Confidence scores

### 3. **Chain-of-Thought** (if enabled)
Look for step-by-step reasoning in specialist outputs:
- "First, analyzing..."
- "Next, considering..."
- "Finally, concluding..."

### 4. **Human-in-the-Loop Prompts** (if --dev)
```
About to execute: logistics_specialist
Current state summary: 18 articles, 0 specialist reports
Proceed? (y/n/skip):
```

---

## 🚨 Common Issues & Solutions

### Issue: "NewsAPI key not found"
**Solution**: Make sure `.env` file exists with `NEWSAPI_KEY=your_key_here`

### Issue: "Groq API key not found"
**Solution**: Add `GROQ_API_KEY=your_key_here` to `.env`

### Issue: Cache not working
**Solution**: Check logs for "Cache HIT" vs "Cache MISS". First run is always miss.

### Issue: No articles retrieved
**Solution**: 
1. Check NewsAPI rate limit (100 requests/day on free tier)
2. Try broader query terms
3. Check internet connection

### Issue: Human-in-the-loop not working
**Solution**: Make sure you're using `--dev` flag

---

## 📈 Success Indicators

✅ **Caching Working**: See "Cache HIT" on repeated queries within 10 minutes
✅ **Reflection Enabled**: See reflection critique in specialist reports
✅ **CoT Enabled**: See step-by-step reasoning in outputs
✅ **HITL Working**: Prompts appear before each specialist
✅ **All Commands Work**: All commands in list above run without errors

---

## 🎯 Quick Validation Checklist

- [ ] Environment variables set in `.env`
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] Basic command works: `python main.py --query "test" --output test.json`
- [ ] Caching verified: Run same query twice, see "Cache HIT"
- [ ] HITL verified: Run with `--dev`, see prompts
- [ ] Reflection enabled: See "Reflection pattern: ENABLED" in output
- [ ] CoT enabled: See "Chain-of-Thought pattern: ENABLED" in output
- [ ] Real query works: Try "nvidia ai chips" or similar
- [ ] Memory stats work: `python main.py --memory-stats`
- [ ] Metrics work: `python main.py --metrics`

---

## 🔬 Advanced Testing

### Performance Test
```bash
# Measure time saved by caching
time python main.py --query "semiconductor shortage"
time python main.py --query "semiconductor shortage"  # Should be faster
```

### Stress Test (watch rate limits!)
```bash
# Different queries
python main.py --query "semiconductor" --output results1.json
python main.py --query "lithium battery" --output results2.json
python main.py --query "port congestion" --output results3.json

# Check cache stats
python main.py --memory-stats
```

### Pattern Comparison
```bash
# With both patterns
python main.py --query "chips" --output with_patterns.json

# Without patterns
python main.py --query "chips" --disable-reflection --disable-cot --output without_patterns.json

# Compare outputs
```

---

## 📝 Notes

1. **Cache Duration**: Default 10 minutes. Change `CACHE_DURATION_MINUTES` in `news_retrieval.py` if needed.

2. **Rate Limits**: NewsAPI free tier = 100 requests/day. Caching helps but plan your tests.

3. **Reflection & CoT**: Enabled by default for testing. In production, you might want to disable for faster processing.

4. **HITL**: Only use in development/testing. Never use in automated production pipelines.

5. **Logging**: Use `--log-level DEBUG` to see all internal operations, but expect verbose output.
