import json,sys
from faster_whisper import WhisperModel
m=WhisperModel(sys.argv[2],device="cpu",compute_type="int8")
import numpy as np
aud=np.fromfile(sys.argv[1],dtype=np.int16).astype(np.float32)/32768
segs,_=m.transcribe(aud,language="es",word_timestamps=True,beam_size=5,
  initial_prompt="Versículo y Contexto. Lucas 2:8, Mateo, Belén, siglo IV, 25 de diciembre, 25 de marzo, Anunciación.")
out=[]
for s in segs:
    print(f"[{s.start:.2f}-{s.end:.2f}] {s.text}")
    for w in s.words: out.append([w.word.strip(),round(w.start,3),round(w.end,3)])
json.dump(out,open("words.json","w"),ensure_ascii=False)
