#!/usr/bin/env python
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(os.path.join(ROOT, "inputs", "audio", "score.json"), encoding="utf-8"))
js = "window.SCORE = " + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + ";\n"
os.makedirs(os.path.join(ROOT, "solution"), exist_ok=True)
open(os.path.join(ROOT, "solution", "data.js"), "w", encoding="utf-8", newline="\n").write(js)
print("wrote data.js", len(js))
