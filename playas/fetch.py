"""Descarga recursos CC0 (Poly Haven, MakeHuman). Uso: python3 fetch.py DESTINO"""
import json,os,sys,urllib.request,subprocess,concurrent.futures as cf
D=sys.argv[1]; os.makedirs(D,exist_ok=True); UA={'User-Agent':'Mozilla/5.0'}
M={'ship_pinnace':'2k','island_tree_01':'1k','island_tree_02':'1k','tree_small_02':'1k','shrub_02':'1k','shrub_03':'1k','shrub_04':'1k','fern_02':'1k','grass_medium_01':'1k','pachira_aquatica_01':'1k','calathea_orbifolia_01':'1k',
 'coast_rocks_01':'1k','rock_moss_set_01':'1k','rock_moss_set_02':'1k','round_wooden_table_01':'2k','wine_bottles_01':'2k','painted_wooden_chair_01':'1k','wooden_crate_01':'1k','dead_tree_trunk':'1k'}
H={'kloofendal_48d_partly_cloudy_puresky':'4k','kloofendal_43d_clear_puresky':'2k'}
T={'coast_sand_01':'2k','aerial_beach_01':'2k','sand_02':'2k','forest_ground_04':'2k','forest_leaves_03':'2k','rusty_painted_metal':'2k','rusty_metal_02':'2k','wood_floor_worn':'2k','painted_plaster_wall':'1k',
 'weathered_brown_planks':'1k','waffle_pique_cotton':'1k','leather_white':'1k','palm_tree_bark':'1k','hessian_230':'1k'}
def get(u,p):
    if os.path.exists(p) and os.path.getsize(p)>0: return
    os.makedirs(os.path.dirname(p),exist_ok=True); err=None
    for i in range(4):
        try:
            b=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=120).read(); open(p+'.t','wb').write(b); os.replace(p+'.t',p); return
        except Exception as e: err=e
    print('FALLO',u,err)
def plan(a):
    try: j=json.load(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/'+a,headers=UA),timeout=60))
    except Exception as e: print('sin',a,e); return []
    if a in M: b=j['blend'][M[a]]['blend']; return [(b['url'],f'{D}/m/{a}/{a}.blend')]+[(v['url'],f'{D}/m/{a}/{k}') for k,v in b['include'].items()]
    if a in H: return [(j['hdri'][H[a]]['hdr']['url'],f'{D}/h/{a}.hdr')]
    o=[]
    for k,n in (('Diffuse','d'),('nor_gl','n'),('Rough','r')):
        kk=[q for q in j if q.lower()==k.lower()]
        if kk: o.append((j[kk[0]][T[a]]['jpg']['url'],f'{D}/t/{a}_{n}.jpg'))
        else: print('falta',a,k)
    return o
jobs=[]
with cf.ThreadPoolExecutor(10) as ex:
    for o in ex.map(plan,[*M,*H,*T]): jobs+=o
    jobs+=[('https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip',f'{D}/mpfb.zip')]
    list(ex.map(lambda x:get(*x),jobs))
if not os.path.exists(f'{D}/mh'):
    if not os.path.exists(f'{D}/mhsys.zip'): subprocess.run(['curl','-sSL','--retry','3','-o',f'{D}/mhsys.zip','https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip'],check=True)
    subprocess.run([sys.executable,'-m','zipfile','-e',f'{D}/mhsys.zip',f'{D}/mh'],check=True)
print(len(jobs),'archivos')
