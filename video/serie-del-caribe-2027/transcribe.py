import sys, json
from faster_whisper import WhisperModel
m = WhisperModel(sys.argv[3], device="cpu", compute_type="int8", cpu_threads=4)
import numpy as np
audio=np.fromfile(sys.argv[1],dtype=np.int16).astype(np.float32)/32768
segs, info = m.transcribe(audio, language="es", word_timestamps=True, beam_size=5,
    initial_prompt="Serie del Caribe, Corea del Sur, Hermosillo, Jalisco, Caracas, Leones del Escogido, Albert Pujols, Miami.")
words=[]
for s in segs:
    for w in s.words:
        words.append({"w":w.word.strip(),"s":round(w.start,3),"e":round(w.end,3)})
json.dump(words, open(sys.argv[2],"w"), ensure_ascii=False, indent=0)
print(" ".join(f"{x['w']}[{x['s']:.2f}]" for x in words))
