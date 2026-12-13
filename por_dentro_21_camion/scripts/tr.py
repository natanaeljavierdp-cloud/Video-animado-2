from faster_whisper import WhisperModel
import json
m=WhisperModel("small",device="cpu",compute_type="int8")
import wave,numpy as np
_wf=wave.open("assets/voz16.wav");_a=np.frombuffer(_wf.readframes(_wf.getnframes()),np.int16).astype(np.float32)/32768
segs,_=m.transcribe(_a,language="es",word_timestamps=True,initial_prompt="¿Por qué el camión de basura no se llena enseguida? Pistones, placa eyectora, vertedero.")
W=[]
for s in segs:
  for w in s.words: W.append({"w":w.word.strip(),"s":round(w.start,2),"e":round(w.end,2)})
json.dump(W,open("words.json","w"),ensure_ascii=False,indent=0)
print(" ".join(f"{x['w']}@{x['s']}" for x in W))
