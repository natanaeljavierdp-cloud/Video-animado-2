from faster_whisper import WhisperModel
import json, numpy as np, wave
wv=wave.open("voz16.wav");A=np.frombuffer(wv.readframes(wv.getnframes()),np.int16).astype(np.float32)/32768
m=WhisperModel("small",device="cpu",compute_type="int8")
segs,_=m.transcribe(A,language="es",word_timestamps=True)
out=[]
for s in segs:
    for w in s.words: out.append([w.word.strip(),round(w.start,2),round(w.end,2)])
json.dump(out,open("words.json","w"),ensure_ascii=False)
print(" ".join(f"{w}@{a}" for w,a,b in out))
