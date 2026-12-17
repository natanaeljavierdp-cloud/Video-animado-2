import json,sys
from faster_whisper import WhisperModel
m=WhisperModel("large-v3",device="cpu",compute_type="int8",cpu_threads=4)
import numpy as np
aud=np.fromfile("voz16.raw",dtype=np.float32)
segs,info=m.transcribe(aud,language="es",word_timestamps=True,beam_size=5,
 initial_prompt="Nicolás Maduro, Cilia Flores, Analisa Torres, Delcy Rodríguez, Manuel Noriega, Manhattan, fiscalía.")
out=[]
for s in segs:
  for w in s.words: out.append({"w":w.word.strip(),"s":round(w.start,3),"e":round(w.end,3)})
json.dump(out,open("words.json","w"),ensure_ascii=False,indent=0)
print(" ".join(f"{o['w']}[{o['s']}]" for o in out))
