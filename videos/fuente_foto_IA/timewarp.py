"""Mapea tiempos de la toma anterior a la nueva usando las palabras alineadas."""
import json, re, unicodedata, difflib, numpy as np
def _n(w):
    w = unicodedata.normalize('NFD', w.lower()); w = ''.join(c for c in w if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]', '', w)
o = json.load(open('words_old.json')); n = json.load(open('words.json'))
sm = difflib.SequenceMatcher(None, [_n(x[0]) for x in o], [_n(x[0]) for x in n], autojunk=False)
xs, ys = [0.0], [0.0]
for a, b, k in sm.get_matching_blocks():
    for i in range(k):
        for j in (1, 2):
            if o[a + i][j] > xs[-1] and n[b + i][j] > ys[-1]:
                xs.append(o[a + i][j]); ys.append(n[b + i][j])
XS, YS = np.array(xs), np.array(ys)
NEW_END = n[-1][2]
def warp(t):
    if t <= XS[-1]: return float(np.interp(t, XS, YS))
    return float(YS[-1] + (t - XS[-1]))
