from faster_whisper import WhisperModel
import json,numpy as np,wave
a=np.frombuffer(wave.open("in/voz16.wav").readframes(10**9),np.int16).astype(np.float32)/32768
m=WhisperModel("medium",device="cpu",compute_type="int8")
segs,_=m.transcribe(a,language="es",word_timestamps=True,beam_size=5)
W=[]
for s in segs:
    for w in s.words: W.append([w.word.strip(),round(w.start,2),round(w.end,2)])
json.dump(W,open("words.json","w"),ensure_ascii=False)
print(" ".join(f"{w}[{a}]" for w,a,b in W))
