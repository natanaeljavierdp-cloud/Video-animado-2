from faster_whisper import WhisperModel
import json
m=WhisperModel("medium",device="cpu",compute_type="int8")
import numpy as np
segs,_=m.transcribe(np.fromfile("voz16.raw",dtype=np.float32),language="es",word_timestamps=True)
W=[]
for s in segs:
    print(f"[{s.start:.2f}-{s.end:.2f}] {s.text}")
    for w in s.words: W.append((round(w.start,2),round(w.end,2),w.word.strip()))
json.dump(W,open("words.json","w"),ensure_ascii=False)
