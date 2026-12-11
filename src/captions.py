#!/usr/bin/env python3
"""timings.json -> captions.ass  (one bold word at a time, lower-middle, like the reference shorts)"""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
cfg = json.loads((ROOT / "config.json").read_text())
tim = json.loads((ROOT / "assets/timings.json").read_text())
W, H = cfg["width"], cfg["height"]


def ts(x):
    h, m, s = int(x // 3600), int(x % 3600 // 60), x % 60
    return f"{h}:{m:02d}:{s:05.2f}"


head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Word,Archivo Black,{int(H*0.043)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,{int(H*0.0055)},{int(H*0.003)},2,40,40,{int(H*0.36)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
words = tim["words"]
lines = []
for i, w in enumerate(words):
    start = w["start"]
    end = words[i + 1]["start"] if i + 1 < len(words) else tim["duration"] + 0.4
    if end - start > 0.9:            # don't hold a word across a long pause
        end = start + 0.9
    lines.append(f"Dialogue: 0,{ts(start)},{ts(end)},Word,,0,0,0,,{{\\fscx92\\fscy92\\t(0,70,\\fscx100\\fscy100)}}{w['w']}")
(ROOT / "captions.ass").write_text(head + "\n".join(lines) + "\n")
print("wrote captions.ass", len(lines), "words")
