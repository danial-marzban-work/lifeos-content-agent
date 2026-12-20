import os

# analyze.py reads this at import time. This value is fake and tests must stay offline.
os.environ.setdefault("GEMINI_API_KEY", "offline-test-not-a-real-key")
