from faster_whisper import WhisperModel
import json
m=WhisperModel('small',device='cpu',compute_type='int8',download_root='wmodels')
segs,_=m.transcribe(__import__('numpy').fromfile('voz16.raw',dtype='float32'),language='es',word_timestamps=True,initial_prompt="Karen Casado Minyety, Abinader, Carolina Mejía, Eliezer Salvador, El Chey, Ley 53-07, artículo 192, Sandoval Legal.")
W=[]
for s in segs:
  for w in s.words: W.append([w.word.strip(),round(w.start,2),round(w.end,2)])
json.dump(W,open('words.json','w'),ensure_ascii=False)
print(' '.join(f"{w}@{s}" for w,s,e in W))
