#!/bin/bash
# Prepara el servidor de render (Blender + recursos)
set -e; cd /root/work
(apt-get update -qq && apt-get install -y -qq libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libegl1 libxkbcommon0 libsm6 libice6 xz-utils ffmpeg >/dev/null; echo apt ok) &
(mkdir -p blender && curl -sf https://download.blender.org/release/Blender4.5/blender-4.5.18-linux-x64.tar.xz | tar xJ -C blender --strip-components=1; echo blender ok) &
(pip install -q pillow numpy --break-system-packages 2>/dev/null || pip install -q pillow numpy; python3 repo/pasaporte-2027/prep.py data && python3 repo/pasaporte-2027/art.py art) &
wait; echo LISTO
