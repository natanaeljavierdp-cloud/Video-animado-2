import json,sys
from faster_whisper import WhisperModel
m=WhisperModel("large-v3",device="cpu",compute_type="int8",cpu_threads=4)
import numpy as np
segs,_=m.transcribe(np.fromfile(sys.argv[1],dtype=np.float32),language="es",word_timestamps=True,beam_size=5,vad_filter=False,
 initial_prompt="En dos mil veintisiete, México va a crecer menos que Guatemala, El Salvador y República Dominicana. Guyana, petróleo, Paraguay, Panamá, Argentina, Brasil.")
w=[]
for s in segs:
  for x in s.words: w.append(dict(w=x.word.strip(),s=round(x.start,3),e=round(x.end,3)))
json.dump(w,open(sys.argv[2],"w"),ensure_ascii=False,indent=0)
print(" ".join(f"{x['w']}[{x['s']}]" for x in w))
