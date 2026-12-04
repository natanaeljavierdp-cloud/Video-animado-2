from faster_whisper import WhisperModel
import json
m=WhisperModel("medium",device="cpu",compute_type="int8")
segs,_=m.transcribe(__import__("numpy").frombuffer(open("voz16.wav","rb").read()[44:],dtype="<i2").astype("float32")/32768,language="es",word_timestamps=True,initial_prompt="API, ChatGPT, Claude, Dinero Sin Filtro.")
W=[]
for s in segs:
    for w in s.words: W.append([w.word.strip(),round(w.start,2),round(w.end,2)])
json.dump(W,open("words.json","w"),ensure_ascii=False)
for w in W: print(*w)
