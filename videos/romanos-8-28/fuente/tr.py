from faster_whisper import WhisperModel
import json, numpy as np, wave
wf=wave.open("voz16.wav");a=np.frombuffer(wf.readframes(wf.getnframes()),np.int16).astype(np.float32)/32768
m=WhisperModel("small",device="cpu",compute_type="int8")
segs,_=m.transcribe(a,language="es",word_timestamps=True,beam_size=5)
W=[]
for s in segs:
    for w in s.words: W.append([w.word.strip(),round(w.start,3),round(w.end,3)])
json.dump(W,open("words.json","w"),ensure_ascii=False)
print(" ".join(f"{w[0]}@{w[1]}" for w in W))
