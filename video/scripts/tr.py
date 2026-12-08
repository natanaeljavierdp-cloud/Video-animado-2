import json
from faster_whisper import WhisperModel
m=WhisperModel('medium',device='cpu',compute_type='int8')
import numpy as np
segs,_=m.transcribe(np.fromfile('voz16.raw',dtype=np.float32),language='es',word_timestamps=True,initial_prompt="Jesús convirtió el agua en vino. Juan capítulo dos. Caná, tinajas, carbono, Versículo y Contexto.")
W=[]
for s in segs:
    for w in s.words: W.append([w.word.strip(),round(w.start,2),round(w.end,2)])
json.dump(W,open('words.json','w'),ensure_ascii=False)
print(' '.join(f"{w}@{s}" for w,s,e in W))
