import json,sys
from faster_whisper import WhisperModel
m=WhisperModel("medium",device="cpu",compute_type="int8",cpu_threads=4)
import subprocess,numpy as np
raw=subprocess.run(["ffmpeg","-v","error","-i",sys.argv[1],"-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout
aud=np.frombuffer(raw,np.float32)
segs,info=m.transcribe(aud,language="es",word_timestamps=True,beam_size=5,vad_filter=False)
out=[]
for s in segs:
    for w in s.words: out.append(dict(w=w.word.strip(),s=round(w.start,3),e=round(w.end,3)))
json.dump(out,open(sys.argv[2],"w"),ensure_ascii=False,indent=0)
print(len(out)); print(" ".join(f"{o['w']}[{o['s']:.2f}]" for o in out))
