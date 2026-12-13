import json,sys
from faster_whisper import WhisperModel
m=WhisperModel("small",device="cpu",compute_type="int8")
import wave,numpy as np
wf=wave.open(sys.argv[1]);a=np.frombuffer(wf.readframes(wf.getnframes()),np.int16).astype(np.float32)/32768
segs,_=m.transcribe(a,language="es",word_timestamps=True,beam_size=5)
out=[]
for s in segs:
    for w in s.words: out.append([w.word.strip(),round(w.start,2),round(w.end,2)])
json.dump(out,open(sys.argv[2],"w"),ensure_ascii=False)
print(" ".join(f"{w}[{a}]" for w,a,b in out))
