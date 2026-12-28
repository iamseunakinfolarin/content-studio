#!/usr/bin/env python3
"""add_line.py <key> <duration> <url> "<w|start|end w|start|end ...>"  : download a voice line and record its timings."""
import json, sys, subprocess, os
key, dur, url, words = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4]
ws = []
for t in words.split():
    w, s, e = t.rsplit('|', 2)
    ws.append({"text": w, "start": float(s), "end": float(e)})
subprocess.run(["curl", "-sf", "--max-time", "120", "-o", f"voice/{key}.mp3", url], check=True)
p = "voice/timings.json"
d = json.load(open(p)) if os.path.exists(p) else {}
d[key] = {"text": " ".join(w["text"] for w in ws), "duration_secs": dur, "words": ws}
json.dump(d, open(p, "w"), indent=1, ensure_ascii=False)
print(key, len(ws), "words", os.path.getsize(f"voice/{key}.mp3"), "bytes")
