#!/usr/bin/env python3
"""Print the GitHub Actions matrix: frame chunks.  usage: plan.py CHUNK [START END]"""
import json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
cfg = json.loads((ROOT / "config.json").read_text())
tim = json.loads((ROOT / "assets/timings.json").read_text())
total = int(math.ceil((tim["duration"] + cfg["tail_seconds"]) * cfg["fps"]))
chunk = int(sys.argv[1]) if len(sys.argv) > 1 else 24
s = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] else 0
e = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] else total
e = min(e, total)
inc = [{"start": a, "end": min(a + chunk, e)} for a in range(s, e, chunk)]
print(json.dumps({"include": inc}))
print(f"total_frames={total}", file=sys.stderr)
