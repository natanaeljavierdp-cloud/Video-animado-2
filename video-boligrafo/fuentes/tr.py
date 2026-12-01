from faster_whisper import WhisperModel
import json
m=WhisperModel("small",device="cpu",compute_type="int8")
import numpy as np; a=np.fromfile("voice.raw",dtype=np.float32)
segs,_=m.transcribe(a,language="es",word_timestamps=True)
out=[]
for s in segs:
    print(f"[{s.start:.2f}-{s.end:.2f}] {s.text}")
    for w in s.words: out.append((round(w.start,2),round(w.end,2),w.word.strip()))
json.dump(out,open("words.json","w"),ensure_ascii=False)
