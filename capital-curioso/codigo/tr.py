from faster_whisper import WhisperModel
import json, soundfile as sf
m=WhisperModel('small',device='cpu',compute_type='int8',cpu_threads=4)
s,_=m.transcribe(sf.read('in/v16.wav',dtype='float32')[0],language='es',word_timestamps=True,beam_size=5)
W=[(round(w.start,2),round(w.end,2),w.word.strip()) for g in s for w in g.words]
json.dump(W,open('words.json','w'),ensure_ascii=False)
print(' '.join(f'{a}:{w}' for a,b,w in W), W[-1])
