"""Descarga modelos, texturas y cielos CC0 de Poly Haven + costas (Natural Earth, dominio publico)."""
import json,urllib.request,os,sys
from concurrent.futures import ThreadPoolExecutor
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True)
UA={'User-Agent':'Mozilla/5.0'}
def get(u):
    for i in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=90).read()
        except Exception as e: err=e
    raise err
def save(u,p):
    if os.path.exists(p) and os.path.getsize(p)>0: return
    os.makedirs(os.path.dirname(p),exist_ok=True); d=get(u); open(p,'wb').write(d)
MODELS='dutch_ship_large_01 dutch_ship_large_02 dutch_ship_medium dutch_ship_large_02 dutch_ship_medium ship_pinnace wooden_spoon yellow_onion food_lime_01 pot_enamel_01 street_lamp_01 potted_plant_04 fern_02 shrub_03 pachira_aquatica_01 wicker_basket_01 painted_wooden_chair_01 bananas calathea_orbifolia_01 food_avocado_01 wooden_barrels_01 wooden_bowl_01'.split()
TEX='wood_table_worn wood_table_001 cobblestone_floor_04 painted_plaster_wall blue_plaster_weathered clay_roof_tiles_02 leafy_grass forrest_ground_01 bark_brown_02 brown_planks_03 blue_painted_planks rusty_metal_02 grass_path_2 floor_tiles_04 aerial_grass_rock'.split()
HDRI='qwantani_afternoon kiara_9_dusk kiara_5_noon table_mountain_1_puresky qwantani_sunset ivy_beach_afternoon'.split()
jobs=[]
def model(m):
    f=json.loads(get('https://api.polyhaven.com/files/'+m))
    b=f['blend']; r='1k' if '1k' in b else sorted(b)[0]; e=b[r]['blend']
    jobs.append((e['url'],f'{OUT}/models/{m}/{m}.blend'))
    for k,v in e.get('include',{}).items(): jobs.append((v['url'],f'{OUT}/models/{m}/{k}'))
def tex(m):
    f=json.loads(get('https://api.polyhaven.com/files/'+m))
    for k,s in (('Diffuse','diff'),('Rough','rough'),('nor_gl','nor')):
        if k in f: jobs.append((f[k]['2k']['jpg']['url'],f'{OUT}/tex/{m}_{s}.jpg'))
def hdr(m):
    f=json.loads(get('https://api.polyhaven.com/files/'+m)); jobs.append((f['hdri']['2k']['hdr']['url'],f'{OUT}/hdri/{m}.hdr'))
with ThreadPoolExecutor(8) as ex:
    for r in [ex.submit(model,m) for m in MODELS]+[ex.submit(tex,m) for m in TEX]+[ex.submit(hdr,m) for m in HDRI]:
        try: r.result()
        except Exception as e: print('ERR',e)
jobs.append(('https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_land.geojson',f'{OUT}/land.json'))
jobs.append(('https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_land.geojson',f'{OUT}/land10.json'))
jobs.append(('https://raw.githubusercontent.com/google/fonts/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf',f'{OUT}/Montserrat.ttf'))
with ThreadPoolExecutor(8) as ex:
    for r,j in [(ex.submit(save,*j),j) for j in jobs]:
        try: r.result()
        except Exception as e: print('ERR',j[0],e)
print('OK',len(jobs))
