from faster_whisper import WhisperModel
import json
m=WhisperModel('small',device='cpu',compute_type='int8',cpu_threads=4)
s,i=m.transcribe(__import__('numpy').fromfile('audio/v16.raw','int16').astype('float32')/32768,language='es',word_timestamps=True,initial_prompt='Navidad, Niño Dios, Caracas, posadas, Reyes Magos, grama, camellos, Vieja Belén, Capital Curioso.')
w=[(x.word.strip(),round(x.start,2),round(x.end,2)) for g in s for x in g.words]
json.dump(w,open('audio/words.json','w'),ensure_ascii=False)
print(' '.join(f'{a}|{b}' for a,b,c in w))
