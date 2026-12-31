#!/bin/bash
# Prepara el servidor: dependencias, Blender, recursos y personajes
set -e; cd /root; export DEBIAN_FRONTEND=noninteractive
apt-get update -qq; apt-get install -y -qq python3 curl xz-utils ffmpeg libegl1 libgl1 libglx-mesa0 libglvnd0 libx11-6 libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libice6 libgomp1 mesa-utils-bin python3-pil >/dev/null
mkdir -p /usr/share/glvnd/egl_vendor.d; echo '{"file_format_version":"1.0.0","ICD":{"library_path":"libEGL_nvidia.so.0"}}' > /usr/share/glvnd/egl_vendor.d/10_nvidia.json
(cd /root && [ -d bl ] || (curl -sL --retry 3 https://download.blender.org/release/Blender4.5/blender-4.5.18-linux-x64.tar.xz | tar xJ && mv blender-4.5.18-linux-x64 bl)) &
python3 /root/code/fetch.py /root/A; wait
/root/bl/blender -b --command extension install-file -r user_default -e /root/A/mpfb.zip | tail -1
/root/bl/blender -b --python-exit-code 1 --python /root/code/humans.py -- /root/A /root/humans.blend > /root/hum.log 2>&1
ls -la /root/humans.blend; echo SETUP_OK
