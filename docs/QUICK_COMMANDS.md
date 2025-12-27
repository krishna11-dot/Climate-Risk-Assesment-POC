# Quick Commands - Copy & Paste These!

## ⚡ SIMPLEST COMMANDS (Use These!)

### 1. Basic Analysis
```bash
python main.py --query "chip shortage"
```
**What it does:** Analyzes "chip shortage" and shows results on screen

---

### 2. Different Query
```bash
python main.py --query "port congestion"
```
**What it does:** Analyzes "port congestion" instead

---

### 3. Save Results to File
```bash
python main.py --query "factory fire" --output my_results.json
```
**What it does:** Same as #1 but saves full details to `my_results.json`

---

### 4. See Past Analyses
```bash
python main.py --memory-stats
```
**What it does:** Shows how many analyses you've done

---

## 📖 HOW TO READ JSON FILES (Easy Way)

### Option 1: Use Notepad (Windows)
```bash
notepad my_results.json
```

### Option 2: Use VSCode
```bash
code my_results.json
```

### Option 3: View in Browser
1. Open Chrome/Firefox
2. Drag `my_results.json` into browser
3. Install "JSON Viewer" extension (makes it pretty)

---

## 🎯 WHAT EACH PART MEANS

When you run a command, you see this:

```
================================================================================
  SUPPLY CHAIN RISK ANALYSIS - RESULTS
================================================================================

[!!!] OVERALL RISK LEVEL: HIGH          ← How serious is it?
--------------------------------------------------------------------------------

WHAT THIS MEANS:                         ← Plain English explanation
  The chip shortage will cause delays...

KEY RISKS IDENTIFIED:                    ← Main problems found
  (These are the main problems found)
  1. Apple facing 230% premium...
  2. Port congestion causing delays...

RECOMMENDED ACTIONS:                     ← What to do about it
  (What you should do to reduce risk)
  1. Priority: HIGH | When: immediate    ← Do this NOW
     Action: Diversify suppliers...
     Who: Logistics Team

ANALYSIS DETAILS:                        ← Technical info
  News Articles Analyzed: 13
  Expert Specialists Consulted: logistics, manufacturing
  Chain-of-Thought: Used (6 reasoning steps)
  Analysis Confidence: 85%
```

---

## ❓ WHY JSON?

**Simple Answer:**
- **Screen output** = Summary (easy to read)
- **JSON file** = Complete backup (for records/debugging)

**You only need to read the screen output!**

The JSON file is automatic - like how Word auto-saves your document.

---

## 🆘 IF YOU SEE ERRORS

### Error: "Failed to invoke LLM after 3 attempts"
**Cause:** Hit API rate limit (you ran too many tests)
**Fix:** Wait 1 hour OR use different API key

### Error: "0 articles retrieved"
**Cause:** Query too specific (NewsAPI didn't find articles)
**Fix:** Use broader terms:
- ❌ Bad: "TSMC factory fire December 26 2025"
- ✅ Good: "semiconductor factory shutdown"

### Error: "ModuleNotFoundError"
**Cause:** Virtual environment not activated
**Fix:**
```bash
.venv\Scripts\activate
```

---

## 🚀 COMPLETE TEST WORKFLOW

```bash
# Step 1: Activate environment
.venv\Scripts\activate

# Step 2: Run analysis
python main.py --query "chip shortage"

# Step 3: Done! Read the output on screen
```

That's it!

---

## 📝 NOTES

- **Don't worry about JSON files** - they're automatic backups
- **Just read the screen** - that's all you need
- **Commands are simple** - just change the query text
- **If rate limited** - wait 1 hour, it's normal

**Last Updated:** December 26, 2025
