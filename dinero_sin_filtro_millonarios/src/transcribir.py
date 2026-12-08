import json, subprocess, numpy as np, sys
from faster_whisper import WhisperModel
raw = subprocess.run(['ffmpeg','-v','error','-i','assets/voz.mp3','-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout
a = np.frombuffer(raw, np.float32)
m = WhisperModel(sys.argv[1] if len(sys.argv)>1 else 'medium', device='cpu', compute_type='int8')
segs,_ = m.transcribe(a, language='es', word_timestamps=True, beam_size=5)
W=[]
for s in segs:
    print(s.text)
    for w in s.words: W.append({'w':w.word.strip(),'s':round(w.start,3),'e':round(w.end,3)})
json.dump(W, open('src/words_raw.json','w'), ensure_ascii=False, indent=0)
