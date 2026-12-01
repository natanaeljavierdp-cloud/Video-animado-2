from faster_whisper import WhisperModel
import json,sys
m=WhisperModel(sys.argv[2],device="cpu",compute_type="int8")
segs,_=m.transcribe(__import__("numpy").fromfile(sys.argv[1],dtype="float32"),language="es",word_timestamps=True,beam_size=5,initial_prompt="Isaías 7:14, almá, parthenos, Septuaginta, Mateo 1:23, Acaz, Emanuel.")
out=[]
for s in segs:
  print(s.start,s.end,s.text)
  for w in s.words: out.append([w.word.strip(),round(w.start,3),round(w.end,3)])
json.dump(out,open("words.json","w"),ensure_ascii=False,indent=0)
