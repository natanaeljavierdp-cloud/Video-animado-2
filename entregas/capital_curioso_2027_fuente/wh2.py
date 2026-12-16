import sys,numpy as np
from faster_whisper import WhisperModel
m=WhisperModel("large-v3",device="cpu",compute_type="int8",cpu_threads=4)
segs,_=m.transcribe(np.fromfile(sys.argv[1],dtype=np.float32),language="es",word_timestamps=True,beam_size=5)
for s in segs:
  print(" ".join(f"{x.word.strip()}[{50.5+x.start:.2f}-{50.5+x.end:.2f}]" for x in s.words))
