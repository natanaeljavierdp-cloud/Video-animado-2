"""descarga las texturas (ambientCG CC0), HDRI y modelos (Poly Haven CC0) y la malla humana (MakeHuman/MPFB CC0)
python3 -I get_assets.py carpeta_destino"""
import urllib.request,json,sys,os,zipfile,io,concurrent.futures as cf
S=sys.argv[1];H={'User-Agent':'video-tool'}
def g(u,t=200):return urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=t).read()
def w(p,b):
    os.makedirs(os.path.dirname(p),exist_ok=True);open(p,'wb').write(b)
def acg(n):
    z=zipfile.ZipFile(io.BytesIO(g(f'https://ambientcg.com/get?file={n}_2K-JPG.zip')))
    for k in z.namelist():
        for t in('Color','Roughness','Displacement'):
            if k.endswith('_'+t+'.jpg'):w(f'{S}/tex/{n}_{t}.jpg',z.read(k))
def hdr(n,r):w(f'{S}/tex/{n}.hdr',g(f'https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/{r}/{n}_{r}.hdr'))
def mod(m):
    d=json.loads(g('https://api.polyhaven.com/files/'+m))['gltf']['1k']['gltf'];b=f'{S}/models/{m}/';w(b+'m.gltf',g(d['url']))
    for k,v in d['include'].items():w(b+k,g(v['url']))
def mh():
    z=zipfile.ZipFile(io.BytesIO(g('https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip')))
    for k in z.namelist():
        if not k.endswith('/') and '..' not in k and (k=='data/3dobjs/base.obj' or (k.startswith('data/rigs/standard/') and 'default' in k) or k.startswith('data/targets/macrodetails/')):w(f'{S}/mh/{k}',z.read(k))
T='Ground080 Ground093C Fabric030 Fabric026 Leather026 Leather037 Planks037A Wood049 Paper001 Paper006 Rope001 Rock061 PaintedPlaster017 Clay002'.split()
MO='namaqualand_boulder_02 namaqualand_boulder_05 namaqualand_stones_01 dry_branches_medium_01 wild_rooibos_bush brass_vase_01'.split()
J=[(acg,t) for t in T]+[(mod,m) for m in MO]+[(mh,)]
def run(j):
    for k in range(4):
        try:j[0](*j[1:]);return 'ok',j[1:]
        except Exception as e:x=repr(e)[:120]
    return 'ERR',j[1:],x
with cf.ThreadPoolExecutor(8) as ex:
    for r in ex.map(run,J):print(*r,flush=True)
print('ASSETS LISTO',flush=True)
