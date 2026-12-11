"""Split speech by energy and transcribe each chunk in English and Arabic (word timestamps).
Usage: python3 transcribe_chunks.py audio16k.wav path/to/faster-whisper-small
"""
import sys
import wave

import numpy as np
from faster_whisper import WhisperModel

m = WhisperModel(sys.argv[2], device="cpu", compute_type="int8", cpu_threads=4)
w = wave.open(sys.argv[1])
a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
sr = 16000
h = int(0.05 * sr)
db = np.array([20 * np.log10(np.sqrt(np.mean(a[i:i + h] ** 2)) + 1e-9) for i in range(0, len(a) - h, h)])
thr = np.percentile(db, 30) + 6
speech = db > thr
segs, cur = [], None
for i, s in enumerate(speech):
    t = i * 0.05
    if s:
        if cur and t - cur[1] <= 0.35:
            cur[1] = t + 0.05
        else:
            if cur:
                segs.append(cur)
            cur = [t, t + 0.05]
if cur:
    segs.append(cur)
segs = [x for x in segs if x[1] - x[0] >= 0.25]
for st, en in segs:
    c = a[int(max(0, st - 0.1) * sr):int((en + 0.1) * sr)]
    out = {}
    for lang in ("en", "ar"):
        s, _ = m.transcribe(c, language=lang, beam_size=5, condition_on_previous_text=False, temperature=0, word_timestamps=True)
        s = list(s)
        out[lang] = (" ".join(x.text.strip() for x in s),
                     [(y.word.strip(), round(y.start + max(0, st - 0.1), 2)) for x in s for y in x.words])
    print(f"[{st:6.2f}-{en:6.2f}] EN: {out['en'][0][:110]} | AR: {out['ar'][0][:70]}")
    if out["en"][1]:
        print("      ", out["en"][1][:16])
