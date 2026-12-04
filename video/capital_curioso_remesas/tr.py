from faster_whisper import WhisperModel
import json
m=WhisperModel("medium",device="cpu",compute_type="int8")
import numpy as np
audio=np.fromfile("narr.f32",dtype=np.float32)
segs,_=m.transcribe(audio,language="es",word_timestamps=True,initial_prompt="Capital Curioso. Finabien. Navidad, remesas, impuesto del uno por ciento.")
W=[]
for s in segs:
  print(f"{s.start:.2f}-{s.end:.2f} {s.text}")
  for w in s.words: W.append([w.word.strip(),round(w.start,3),round(w.end,3)])
json.dump(W,open("words.json","w"),ensure_ascii=False)
