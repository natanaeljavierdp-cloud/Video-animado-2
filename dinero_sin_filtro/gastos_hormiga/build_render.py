# Arma render.py: motor del primer video (tarjeta de crédito) + escenas de Gastos Hormiga.
import re
L = open('ref/render_tarjeta.py', encoding='utf-8').read().split('\n')
def rng(a, b): return '\n'.join(L[a - 1:b])
head = rng(1, 255)
head = head.replace('"¿Por qué el banco te da tarjeta de crédito tan fácil?"', '"Los gastos hormiga"')
head = head.replace('AUDIO_DUR = 79.804082', 'AUDIO_DUR = 49.554286').replace('# 1916', '# 1190')
head = head.replace("os.path.join(ASSETS, 'logo.png')", "os.path.join(ASSETS, 'logo_dinero_sin_filtro.png')")
parts = [head, rng(311, 320), rng(348, 361), rng(492, 496), rng(530, 627)]
scenes = open('scenes_part.py', encoding='utf-8').read()
scenes = scenes.replace("d.line(S([(300, 230), (380, 300), (430, 270)])", "d.line(S([(300, 230), (375, 295), (415, 268)])").replace("S([(408, 248), (448, 288)])", "S([(398, 250), (434, 286)])")
tail = rng(1302, 1484)
tail = tail.replace('LEAKS = [13.50, 27.40, 31.55, 47.70, 61.90, 65.40, 74.60]', 'LEAKS = LEAKS_T')
tail = tail.replace('FLASHES = [(11.30, 0.55), (42.98, 0.55), (57.72, 0.35), (30.50, 0.18), (65.40, 0.15)]', 'FLASHES = FLASHES_T')
tail = tail.replace('ZOOMS = [(31.55, 1.0), (47.70, 1.0)]', 'ZOOMS = ZOOMS_T')
tail = tail.replace('if scene_idx != 9:\n        draw_subs', 'if scene_idx != LAST_SCENE:\n        draw_subs')
tail = tail.replace("if scene_idx != 9 or t < 74.8:\n        la = 1.0 if scene_idx != 9 else 1 - seg(t, 74.6, 74.8)",
                    "if scene_idx != LAST_SCENE or t < 44.80:\n        la = 1.0 if scene_idx != LAST_SCENE else 1 - seg(t, 44.55, 44.80)")
tail = tail.replace('fo = sst(79.45, DUR - 1 / FPS, t)', 'fo = sst(FADE0, DUR - 1 / FPS, t)')
for k in ('LEAKS_T', 'FLASHES_T', 'ZOOMS_T', 'LAST_SCENE', 'FADE0'): assert k in tail or k in scenes, k
assert 'scene_idx != 9' not in tail and '79.45' not in tail
open('render.py', 'w', encoding='utf-8').write('\n\n'.join(parts + [scenes, tail]) + '\n')
print('ok')
