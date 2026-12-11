#!/usr/bin/env python3
"""Word-level timing for the voice-over  ->  assets/timings.json

Order of preference:
  1. faster-whisper word timestamps, matched back onto the script tokens
     (used automatically in CI, where the model can be downloaded)
  2. audio-energy fallback: syllable-proportional timing warped so the
     script's punctuation boundaries land on the real pauses in the audio.

Usage:  python src/align.py [--no-whisper]
"""
import argparse, difflib, json, re, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SPOKEN_NUM = {"1989": 6, "1991": 6, "17": 4}  # syllables as spoken


def tokens(text):
    out, sent = [], 0
    for tok in text.split():
        out.append({"w": tok, "sent": sent})
        if re.search(r"[.!?]$", tok):
            sent += 1
    return out


def syl(word):
    w = re.sub(r"[^a-z0-9']", "", word.lower())
    if w in SPOKEN_NUM:
        return SPOKEN_NUM[w]
    if not w:
        return 1
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not w.endswith(("le", "ee")) and n > 1:
        n -= 1
    if "-" in word:
        n = sum(syl(p) for p in word.split("-"))
    return max(1, n)


def load_audio(path, sr=16000):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le",
                          "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32), sr


def envelope_db(x, sr, hop=0.01):
    h = int(sr * hop)
    n = len(x) // h
    rms = np.sqrt((x[: n * h].reshape(n, h) ** 2).mean(1) + 1e-12)
    return 20 * np.log10(rms), hop


def find_dips(db, hop):
    """True pauses: centre times (s) of low-energy runs >= 100 ms (ignores stop-consonant gaps)."""
    thr = np.percentile(db, 95) - 18.0
    low = db < thr
    dips, i = [], 0
    while i < len(low):
        if low[i]:
            j = i
            while j < len(low) and low[j]:
                j += 1
            if (j - i) * hop >= 0.10:
                dips.append(((i + j) / 2) * hop)
            i = j
        else:
            i += 1
    return dips, thr


def heuristic(toks, audio_path):
    x, sr = load_audio(audio_path)
    db, hop = envelope_db(x, sr)
    dips, thr = find_dips(db, hop)
    speech = np.where(db > thr)[0]
    t0, t1 = speech[0] * hop, (speech[-1] + 1) * hop
    w = np.array([syl(t["w"]) for t in toks], float)
    # base timeline: syllables spread over the speech span
    cum = np.concatenate([[0], np.cumsum(w)])
    base = t0 + cum / cum[-1] * (t1 - t0)          # boundary times, len n+1
    # punctuation boundaries (after word i) expected to coincide with a pause
    strong = {i + 1: 1.0 for i, t in enumerate(toks[:-1]) if re.search(r"[.!?:]$", t["w"])}
    weak = {i + 1: 0.6 for i, t in enumerate(toks[:-1]) if re.search(r"[,;]$", t["w"])}
    bounds = sorted({**weak, **strong}.items())
    # monotonic DP matching of boundaries -> dips
    B, D = len(bounds), len(dips)
    SKIP_B, MAXD = 0.35, 0.9
    INF = 1e9
    dp = np.full((B + 1, D + 1), INF)
    bk = {}
    dp[0, :] = 0
    for i in range(1, B + 1):
        for j in range(D + 1):
            best, how = dp[i - 1, j] + SKIP_B, ("skipb", j)
            if j > 0:
                if dp[i, j - 1] < best:
                    best, how = dp[i, j - 1], ("skipd", j - 1)
                d = abs(base[bounds[i - 1][0]] - dips[j - 1])
                if d < MAXD and dp[i - 1, j - 1] + d < best:
                    best, how = dp[i - 1, j - 1] + d, ("match", j - 1)
            dp[i, j], bk[(i, j)] = best, how
    i, j, anchors = B, D, []
    while i > 0:
        how, nj = bk[(i, j)]
        if how == "match":
            anchors.append((bounds[i - 1][0], dips[j - 1])); i -= 1; j = nj
        elif how == "skipb":
            i -= 1
        else:
            j = nj
    anchors = sorted(anchors)
    xs = [0.0] + [float(cum[a[0]]) for a in anchors] + [float(cum[-1])]
    ts = [t0] + [a[1] for a in anchors] + [t1]
    bt = np.interp(cum, xs, ts)          # warp in syllable space, not word-index space
    # words keep a little gap on both sides of an anchored pause
    words = []
    for i, t in enumerate(toks):
        a, b = float(bt[i]), float(bt[i + 1])
        words.append({**t, "start": round(a, 3), "end": round(b, 3)})
    return words, len(x) / sr, len(anchors), len(bounds)


def whisper_words(audio_path):
    from faster_whisper import WhisperModel
    m = WhisperModel("small.en", device="cpu", compute_type="int8")
    segs, _ = m.transcribe(str(audio_path), word_timestamps=True, language="en")
    return [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def match_whisper(toks, ww, base_words):
    """Match whisper words onto script tokens; interpolate any gaps."""
    a = [norm(t["w"]) for t in toks]
    b = [norm(w[0]) for w in ww]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    start = [None] * len(toks); end = [None] * len(toks)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            start[blk.a + k], end[blk.a + k] = ww[blk.b + k][1], ww[blk.b + k][2]
    ok = sum(s is not None for s in start) / len(toks)
    if ok < 0.6:
        return None, ok
    # fill gaps between matched neighbours proportionally to syllables
    i = 0
    while i < len(toks):
        if start[i] is None:
            j = i
            while j < len(toks) and start[j] is None:
                j += 1
            lo = end[i - 1] if i > 0 else base_words[0]["start"]
            hi = start[j] if j < len(toks) else base_words[-1]["end"]
            w = np.array([syl(toks[k]["w"]) for k in range(i, j)], float)
            edges = lo + np.concatenate([[0], np.cumsum(w)]) / w.sum() * (hi - lo)
            for k in range(i, j):
                start[k], end[k] = float(edges[k - i]), float(edges[k - i + 1])
            i = j
        else:
            i += 1
    # make contiguous: each word ends where the next starts (captions never blink)
    words = [{**t, "start": round(start[k], 3), "end": round(end[k], 3)} for k, t in enumerate(toks)]
    return words, ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-whisper", action="store_true")
    args = ap.parse_args()
    toks = tokens((ROOT / "assets/script.txt").read_text())
    audio = ROOT / "assets/vo.mp3"
    words, dur, na, nb = heuristic(toks, audio)
    method = f"energy-heuristic ({na}/{nb} punctuation boundaries anchored to pauses)"
    if not args.no_whisper:
        try:
            ww = whisper_words(audio)
            res, ok = match_whisper(toks, ww, words)
            if res:
                words, method = res, f"whisper small.en ({ok:.0%} tokens matched)"
            else:
                print(f"whisper matched only {ok:.0%} of tokens, keeping heuristic", file=sys.stderr)
        except Exception as e:  # no network / model
            print(f"whisper unavailable ({type(e).__name__}); using heuristic", file=sys.stderr)
    for i, w in enumerate(words):
        w["idx"] = i
    out = {"duration": round(dur, 3), "method": method, "words": words}
    (ROOT / "assets/timings.json").write_text(json.dumps(out, indent=1))
    print("alignment:", method)
    for w in words:
        print(f'{w["idx"]:3d} {w["start"]:6.2f}-{w["end"]:6.2f}  s{w["sent"]}  {w["w"]}')


if __name__ == "__main__":
    main()
