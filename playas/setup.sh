#!/bin/bash
# Prepara el servidor: dependencias, Blender, recursos y personaje
cd /root; export DEBIAN_FRONTEND=noninteractive
apt-get update -qq; apt-get install -y -qq python3 python3-pil python3-numpy curl xz-utils ffmpeg libegl1 libgl1 libglvnd0 libx11-6 libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libice6 libgomp1 >/dev/null
([ -d bl ] || (curl -sL --retry 3 https://download.blender.org/release/Blender4.5/blender-4.5.18-linux-x64.tar.xz | tar xJ && mv blender-4.5.18-linux-x64 bl); echo blender ok) &
python3 /root/code/fetch.py /root/A; wait
/root/bl/blender -b --command extension install-file -r user_default -e /root/A/mpfb.zip | tail -1
/root/bl/blender -b --python-exit-code 1 --python /root/code/humano.py -- /root/A /root/humano.blend > /root/hum.log 2>&1; tail -3 /root/hum.log
/root/bl/blender -b --python-exit-code 1 --python /root/code/barco.py -- /root/A /root/barco.blend 2>&1 | tail -3
ls -la /root/humano.blend; nvidia-smi --query-gpu=name,driver_version --format=csv,noheader; ls /usr/lib/x86_64-linux-gnu | grep -iE "nvoptix|libcuda.so"; echo SETUP_OK
