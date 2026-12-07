from faster_whisper import WhisperModel
import json, numpy as np, wave
wv=wave.open("assets/voz16.wav");a=np.frombuffer(wv.readframes(wv.getnframes()),np.int16).astype(np.float32)/32768
m=WhisperModel("small",device="cpu",compute_type="int8")
segs,_=m.transcribe(a,language="es",word_timestamps=True,initial_prompt="Génesis, nefilim, Set, Caín, Moisés, Hebrón, Versículo y Contexto.")
out=[]
for s in segs:
    for w in s.words: out.append([w.word.strip(),round(w.start,2),round(w.end,2)])
json.dump(out,open("words.json","w"),ensure_ascii=False)
print(len(out))
print(" ".join(f"{w}|{s}" for w,s,e in out))
