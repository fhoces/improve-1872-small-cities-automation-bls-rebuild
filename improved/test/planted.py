"""Each planted error must make test_chain.py fail."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
plants = json.load(open(os.path.join(HERE, "..", "code", "settings.json")))["plant"]
bad = 0
for p in plants:
    r = subprocess.run([sys.executable, os.path.join(HERE, "test_chain.py"), p], capture_output=True, text=True)
    caught = r.returncode == 1 and r.stdout.strip().startswith("T")
    bad += not caught
    print(f"{p}: {'caught' if caught else 'NOT CAUGHT'} | {r.stdout.strip().splitlines()[0] if r.stdout.strip() else r.stderr[-200:]}")
sys.exit(1 if bad else 0)
