#!/bin/bash
# prepara el servidor: Blender (bpy), recursos CC0 (MakeHuman, Poly Haven, ambientCG, anny) y los propios
set -e; export DEBIAN_FRONTEND=noninteractive; H=$(cd "$(dirname "$0")" && pwd); R=$H/recursos
if [ -z "$LOCAL" ]; then (apt-get update -qq; apt-get install -y -qq unzip curl ffmpeg libegl1 libgl1 libglx-mesa0 libxi6 libxkbcommon0 libsm6 libxrender1 libxfixes3 libxxf86vm1 libgomp1 >/dev/null) 2>&1 | tail -3 & 
 (curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null 2>&1; ~/.local/bin/uv venv -q --python 3.13 /opt/v; ~/.local/bin/uv pip install -q --python /opt/v/bin/python bpy==5.3.1 --extra-index-url https://download.blender.org/pypi/ numpy==2.5.3 opencv-python-headless pillow scipy) & wait; fi
mkdir -p /tmp/w/{gen,tex,any/x,npm/package,flags,fonts} /tmp/w3/{mh/sys,hdr,nubes}; cp $R/flags/* /tmp/w/flags/; cp $R/fonts/* /tmp/w/fonts/; cp $R/nubes/* /tmp/w3/nubes/; cp $R/w_cut.json /tmp/w3/; cp $R/w_cut.json /tmp/w/; cp $R/countries-50m.json /tmp/w/npm/package/
cd /tmp/w3; G="curl -sfL --retry 4"
$G -o mh.zip https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip && unzip -qo mh.zip -d mh/sys && rm mh.zip &
$G -o hdr/kloppenheim_06_puresky.hdr https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/kloppenheim_06_puresky_2k.hdr &
for t in Fabric061 Fabric083 Ground054 Leather026 Marble012 Marble021 PavingStones128 Planks037A Rock030 Wicker007A Wood066 ; do ($G -A Mozilla/5.0 -o $t.zip "https://ambientcg.com/get?file=${t}_1K-JPG.zip" && unzip -qo $t.zip -d /tmp/w/tex/$t && rm $t.zip) & done
($G -o anny.whl $(curl -s https://pypi.org/pypi/anny/0.6.2/json | grep -o 'https://files[^"]*none-any.whl' | head -1) && unzip -qo anny.whl -d /tmp/w/any/x && rm anny.whl) &
wait; ls /tmp/w/tex /tmp/w3/mh/sys /tmp/w3/hdr /tmp/w/any/x | tr '\n' ' '; echo LISTO
