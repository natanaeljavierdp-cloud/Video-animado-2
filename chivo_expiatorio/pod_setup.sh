#!/bin/bash
# prepara el servidor: librerias, Blender 4.5.3 y recursos CC0. uso: pod_setup.sh (desde la carpeta del proyecto)
cd $(dirname $0)
(apt-get update -qq; DEBIAN_FRONTEND=noninteractive apt-get install -y -qq xz-utils ffmpeg libegl1 libgl1 libglvnd0 libopengl0 libxkbcommon0 libsm6 libice6 libxi6 libxrender1 libxfixes3 libxxf86vm1 libx11-6 libxext6 procps >/dev/null 2>&1; echo APT) &
(python3 -I get_assets.py $PWD; echo ASSETS) &
(curl -sSL https://download.blender.org/release/Blender4.5/blender-4.5.3-linux-x64.tar.xz -o /w/b.tar.xz; echo DESC) &
wait
mkdir -p blender && tar xJf /w/b.tar.xz -C blender --strip-components=1 && $(ls blender/4.5/python/bin/python3*|head -1) -m pip -q install pillow scipy 2>&1 | grep -v -i -E "notice|warn"
echo SETUP LISTO
