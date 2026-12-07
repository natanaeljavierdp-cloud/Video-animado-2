from faster_whisper import WhisperModel
import json, numpy as np
m=WhisperModel("small",device="cpu",compute_type="int8")
a=np.fromfile("voz.raw",dtype=np.float32)
segs,_=m.transcribe(a,language="es",word_timestamps=True)
out=[]
for s in segs:
    for w in s.words: out.append((round(w.start,2),round(w.end,2),w.word.strip()))
json.dump(out,open("words.json","w"),ensure_ascii=False)
for o in out: print(o)
