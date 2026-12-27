#!/bin/bash
# Prepara el pod: Python 3.13, bpy y texturas CC0 de ambientCG
set -x; cd /root; mkdir -p tex
(apt-get update -q; apt-get install -y -q libegl1 libgl1 libglvnd0 libsm6 libxi6 libxrender1 libxxf86vm1 libxfixes3 libxkbcommon0 libice6 libgomp1 unzip) &
pip install -q uv; uv venv -q -p 3.13 v; uv pip install -q -p v/bin/python bpy==5.2.6 numpy scipy pillow OpenEXR
for t in Planks021 Wood051 Rope001 Rock030 Fabric030; do (mkdir -p tex/$t; curl -sL -o tex/$t.zip "https://ambientcg.com/get?file=${t}_2K-JPG.zip"; unzip -qo tex/$t.zip -d tex/$t) & done; wait
echo LISTO
