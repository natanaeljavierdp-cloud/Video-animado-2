#!/bin/bash
# prepara el servidor: bash pod.sh  (registro en /root/pod.log)
set -e; cd "$(dirname "$0")"; R=$PWD; mkdir -p /root/w; cd /root/w; export ASSETS=/root/w/assets DEBIAN_FRONTEND=noninteractive
(apt-get update -qq && apt-get install -y -qq libegl1 libgl1 libglvnd0 libxi6 libxrender1 libxkbcommon0 libsm6 libxxf86vm1 libxfixes3 libice6 unzip xz-utils ffmpeg wget libgles2 >/dev/null; echo apt ok) &
(wget -q https://download.blender.org/release/Blender4.5/blender-4.5.18-linux-x64.tar.xz -O b.tar.xz && mkdir -p blender && tar xJf b.tar.xz -C blender --strip-components=1; echo blender ok) &
(pip install -q --break-system-packages fonttools brotli scikit-image scipy pillow numpy 2>&1 | tail -1; mkdir -p assets/npz; python3 $R/fetch.py assets | tail -3; python3 $R/sdf_assets.py assets/npz | tail -1; echo activos ok) &
wait; cd assets/mh; for z in sys hair01 dress01 hats01; do mkdir -p x/$z; unzip -qo $z.zip -d x/$z; done; cd ../..
blender/blender -b --command extension install-file -r user_default -e assets/mh/mpfb.zip | tail -1
blender/blender -b --python $R/chars.py -- $ASSETS > chars.log 2>&1; ls -la assets/chars.blend; nvidia-smi --query-gpu=name,driver_version --format=csv,noheader; ls /usr/lib/x86_64-linux-gnu | grep -i -E "EGL_nvidia|GLX_nvidia" || echo SIN_EGL_NVIDIA; echo LISTO
