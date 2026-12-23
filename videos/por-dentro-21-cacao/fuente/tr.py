import json
from faster_whisper import WhisperModel
import wave,numpy as np
wv=wave.open('audio/v16.wav');A=np.frombuffer(wv.readframes(wv.getnframes()),np.int16).astype(np.float32)/32768
m=WhisperModel('medium',device='cpu',compute_type='int8')
seg,_=m.transcribe(A,language='es',word_timestamps=True,beam_size=5)
W=[dict(w=w.word.strip(),s=round(float(w.start),3),e=round(float(w.end),3)) for s in seg for w in s.words]
json.dump(W,open('audio/words.json','w'),ensure_ascii=False)
print(' '.join(f"{w['w']}@{w['s']}" for w in W))
