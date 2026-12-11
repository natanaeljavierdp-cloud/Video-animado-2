from faster_whisper import WhisperModel
import json,sys
m=WhisperModel("large-v3",device="cpu",compute_type="int8",cpu_threads=4)
import soundfile as sf
audio,_=sf.read(sys.argv[1],dtype="float32")
segs,_=m.transcribe(audio,language="es",word_timestamps=True,beam_size=5,
  initial_prompt="Capital Curioso. Colombia, Cuba, Ecuador, El Salvador, Guatemala, Haití y Honduras. Trump. reunificación familiar.")
w=[]
for s in segs:
  for x in s.words: w.append([x.word.strip(),round(x.start,3),round(x.end,3)])
json.dump(w,open(sys.argv[2],"w"),ensure_ascii=False)
print(len(w)); print(" ".join(a for a,_,_ in w))
