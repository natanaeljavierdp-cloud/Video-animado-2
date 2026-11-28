from faster_whisper import WhisperModel
import json,sys
m=WhisperModel("medium",device="cpu",compute_type="int8")
segs,_=m.transcribe(__import__("numpy").fromfile("a.raw",dtype="float32"),language="es",word_timestamps=True,initial_prompt="Lucifer, Lucero, Isaías, Babilonia, Vulgata, Jélel ben Sájar, Venus, Cristo, Pedro.")
out=[]
for s in segs:
    print(f"[{s.start:.2f}-{s.end:.2f}] {s.text}")
    for w in s.words: out.append([w.word.strip(),round(w.start,2),round(w.end,2)])
json.dump(out,open("words.json","w"),ensure_ascii=False)
