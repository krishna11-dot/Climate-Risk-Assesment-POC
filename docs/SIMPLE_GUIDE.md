# Supply Chain POC - Simple Complete Guide  

Last Updated: December 26, 2025 (after all bug fixes)

## QUICK START - Run Everything

Basic test with all features:
  .venv\Scripts\python.exe main.py --query "chip shortage" --log-level INFO

Test with human-in-the-loop:
  .venv\Scripts\python.exe main.py --query "port congestion" --dev

Save full output to JSON:
  .venv\Scripts\python.exe main.py --query "factory shutdown" --output results.json

View past analyses:
  .venv\Scripts\python.exe main.py --memory-stats

## ALL FIXES COMPLETED

1. Risk categorization error (0 articles) - FIXED
2. HITL display bug (__interrupt__) - FIXED  
3. Chain-of-Thought errors - FIXED
4. Output formatting - IMPROVED

Test these fixes:
  .venv\Scripts\python.exe main.py --query "test query that returns 0 articles" --log-level INFO
