from faster_whisper import WhisperModel
import json, numpy as np
aud=np.fromfile("voz16.raw",dtype=np.float32)
m=WhisperModel("large-v3",device="cpu",compute_type="int8")
segs,_=m.transcribe(aud,language="es",word_timestamps=True,beam_size=5)
out=[]
for s in segs:
  for w in s.words: out.append({"w":w.word.strip(),"s":round(w.start,3),"e":round(w.end,3)})
json.dump(out,open("words2.json","w"),ensure_ascii=False,indent=0)
print(len(out))
