"""Descarga activos CC0 (Poly Haven, MakeHuman) y fuentes OFL. uso: fetch.py DESTINO"""
import json,os,sys,urllib.request,concurrent.futures as cf,subprocess,tarfile,zipfile,io
D=sys.argv[1]; os.makedirs(D,exist_ok=True)
def get(u,p=None):
    if p and os.path.exists(p) and os.path.getsize(p)>0: return
    for k in range(4):
        try:
            b=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'asset-fetch/1.0'}),timeout=90).read(); break
        except Exception as e:
            if k==3: raise
    if p is None: return b
    os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb').write(b)
TEX='''brown_mud_leaves_01 park_dirt brown_mud_02 leafy_grass blue_painted_planks green_rough_planks weathered_planks wood_table_worn old_planks_02
corrugated_iron_02 yellow_plaster worn_plaster_wall patterned_terracotta_tiling terracotta_floor_tiles clay_roof_tiles_02 palm_tree_bark stone_wall rough_linen gingham_check bark_brown_02 rustic_stone_wall'''.split()
HD='kloofendal_48d_partly_cloudy_puresky qwantani_late_afternoon_puresky mpumalanga_veld_puresky'.split()
MOD='''bananas lemon yellow_onion wooden_spoon fern_02 shrub_02 shrub_03 shrub_04 pachira_aquatica_01 calathea_orbifolia_01 anthurium_botany_01 fancy_picture_frame_01
WoodenTable_01 wicker_basket_01 potted_plant_02 planter_pot_clay stone_01 dry_branches_medium_01 wooden_bucket_01 nettle_plant weed_plant_02 wooden_bowl_01 jug_01'''.split()
def tex(n):
    j=json.loads(get(f'https://api.polyhaven.com/files/{n}'))
    for k,s in (('Diffuse','diff'),('nor_gl','nor'),('Rough','rough')): get(j[k]['2k']['jpg']['url'],f'{D}/tex/{n}_{s}.jpg')
def hd(n): get(json.loads(get(f'https://api.polyhaven.com/files/{n}'))['hdri']['4k']['hdr']['url'],f'{D}/hdri/{n}.hdr')
def mod(n):
    j=json.loads(get(f'https://api.polyhaven.com/files/{n}'))['gltf']['1k']['gltf']; get(j['url'],f'{D}/models/{n}/{n}.gltf')
    for r,o in j['include'].items(): get(o['url'],f'{D}/models/{n}/{r}')
MH='https://files.makehumancommunity.org/asset_packs/'
def mh(n,u):
    get(u,f'{D}/mh/{n}.zip')
def font(n,w,lang='latin'):
    m=json.loads(get(f'https://registry.npmjs.org/@fontsource/{n}/latest')); t=tarfile.open(fileobj=io.BytesIO(get(m['dist']['tarball'])))
    f=[x for x in t.getnames() if x.endswith(f'-{lang}-{w}-normal.woff2')][0]; os.makedirs(f'{D}/fonts',exist_ok=True)
    open(f'{D}/fonts/{n}.woff2','wb').write(t.extractfile(f).read())
    from fontTools.ttLib import TTFont; q=TTFont(f'{D}/fonts/{n}.woff2'); q.flavor=None; q.save(f'{D}/fonts/{n}.ttf')
jobs=[(tex,n) for n in TEX]+[(hd,n) for n in HD]+[(mod,n) for n in MOD]+[(mh,'sys',MH+'makehuman_system_assets/makehuman_system_assets_cc0.zip'),(mh,'hair01',MH+'hair01/hair01_cc0.zip'),(mh,'dress01',MH+'dress01/dress01_cc0.zip'),(mh,'hats01',MH+'hats01/hats01_cc0.zip'),
 (mh,'mpfb','https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip'),(font,'montserrat','900'),(font,'anton','400')]
with cf.ThreadPoolExecutor(12) as ex:
    fs={ex.submit(j[0],*j[1:]):j for j in jobs}
    for f in cf.as_completed(fs):
        if f.exception(): print('FALLO',fs[f],repr(f.exception())[:200])
print('listo')
