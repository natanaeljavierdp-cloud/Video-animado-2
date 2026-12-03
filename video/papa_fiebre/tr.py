import json,sys
from faster_whisper import WhisperModel
m=WhisperModel("small",device="cpu",compute_type="int8")
import numpy as np
a=np.fromfile(sys.argv[1],dtype=np.float32)
segs,info=m.transcribe(a,language="es",word_timestamps=True,beam_size=5)
out=[]
for s in segs:
    for w in s.words: out.append([round(w.start,3),round(w.end,3),w.word.strip()])
    print(f"{s.start:.2f}-{s.end:.2f} {s.text}")
json.dump(out,open("words.json","w"),ensure_ascii=False)
