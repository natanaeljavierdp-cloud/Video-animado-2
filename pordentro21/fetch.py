"""Descarga los recursos CC0 (Poly Haven, MakeHuman) y la fuente. Uso: python3 fetch.py DESTINO"""
import json,os,sys,urllib.request,subprocess,concurrent.futures as cf
D=sys.argv[1]; os.makedirs(D,exist_ok=True)
UA={'User-Agent':'Mozilla/5.0'}
M={'baseball_01':'2k','baseball_bat':'2k','dutch_ship_large_01':'1k','SchoolDesk_01':'2k','vintage_suitcase':'2k','painted_wooden_shelves':'2k',
 'coast_rocks_01':'1k','coastal_cliff_01':'1k','round_wooden_table_01':'2k','street_lamp_01':'1k','planter_pot_clay':'1k','potted_plant_01':'1k','fishermans_hat':'1k',
 'tree_small_02':'1k','grass_medium_01':'1k','shrub_01':'1k','wicker_basket_01':'1k','wooden_barrels_01':'1k','standing_chalkboard_01':'1k','wooden_crate_01':'1k'}
H={'qwantani_night_puresky':'2k','kloofendal_48d_partly_cloudy_puresky':'2k','qwantani_late_afternoon_puresky':'2k','belfast_sunset_puresky':'2k','small_harbour_sunset':'2k'}
T={'leafy_grass':'2k','sparse_grass':'2k','red_dirt_mud_01':'2k','baseball_playground':'2k','clay_roof_tiles_02':'1k','painted_plaster_wall':'1k','cobblestone_floor_08':'1k',
 'denim_fabric':'1k','cotton_jersey':'1k','leather_white':'2k','weathered_brown_planks':'1k','concrete_wall_008':'1k','sandstone_blocks_05':'1k','wood_shutter':'1k','forrest_ground_01':'1k','plaster_brick_01':'1k','waffle_pique_cotton':'1k'}
def get(u,p):
    if os.path.exists(p) and os.path.getsize(p)>0: return
    os.makedirs(os.path.dirname(p),exist_ok=True)
    for i in range(4):
        try:
            b=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=120).read()
            open(p+'.t','wb').write(b); os.replace(p+'.t',p); return
        except Exception as e: err=e
    print('FALLO',u,err)
def api(a):
    try: return json.load(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/'+a,headers=UA),timeout=60))
    except Exception as e: print('sin',a,e)
jobs=[]
def plan(a):
    j=api(a); o=[]
    if not j: return o
    if a in M:
        b=j['blend'][M[a]]['blend']; o.append((b['url'],f'{D}/m/{a}/{a}.blend'))
        o+=[(v['url'],f'{D}/m/{a}/{k}') for k,v in b['include'].items()]
    elif a in H: o.append((j['hdri'][H[a]]['hdr']['url'],f'{D}/h/{a}.hdr'))
    else:
        for k,n in (('Diffuse','d'),('nor_gl','n'),('Rough','r')):
            for kk in j:
                if kk.lower()==k.lower(): o.append((j[kk][T[a]]['jpg']['url'],f'{D}/t/{a}_{n}.jpg'))
    return o
with cf.ThreadPoolExecutor(10) as ex:
    for o in ex.map(plan,[*M,*H,*T]): jobs+=o
    jobs+=[('https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip',f'{D}/mpfb.zip'),
     ('https://registry.npmjs.org/@fontsource/montserrat/-/montserrat-5.1.0.tgz',f'{D}/mont.tgz')]
    list(ex.map(lambda x:get(*x),jobs))
if not os.path.exists(f'{D}/mh'):
    subprocess.run(['curl','-sL','--retry','3','-o',f'{D}/mhsys.zip','https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip'],check=True)
    subprocess.run([sys.executable,'-m','zipfile','-e',f'{D}/mhsys.zip',f'{D}/mh'],check=True)
os.makedirs(f'{D}/font',exist_ok=True)
subprocess.run(['tar','xzf',f'{D}/mont.tgz','-C',f'{D}/font'])
print(len(jobs),'archivos')
