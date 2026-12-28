#!/bin/bash
# prepara el servidor: librerias, Blender 4.5.9, recursos CC0 y driver OpenGL de NVIDIA
export DEBIAN_FRONTEND=noninteractive; cd /root
(apt-get update -qq; apt-get install -y -qq xz-utils curl ffmpeg libegl1 libgl1 libglx-mesa0 libxi6 libxkbcommon0 libsm6 libxrender1 libxfixes3 libxxf86vm1 python3 >/dev/null) 2>&1 | tail -3
curl -sL https://download.blender.org/release/Blender4.5/blender-4.5.9-linux-x64.tar.xz | tar xJ && ln -sfn /root/blender-4.5.9-linux-x64 /root/blender
python3 /root/v/pordentro21_plato_nacional/fetch.py /root/assets
V=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -1); echo DRIVER $V
if ! ls /usr/lib/x86_64-linux-gnu/libEGL_nvidia.so.* >/dev/null 2>&1; then
 echo instalando GL $V; for u in https://us.download.nvidia.com/XFree86/Linux-x86_64/$V/NVIDIA-Linux-x86_64-$V.run https://us.download.nvidia.com/tesla/$V/NVIDIA-Linux-x86_64-$V.run; do curl -sfL -o nv.run $u && break; done
 sh nv.run -x --target nv >/dev/null 2>&1; cd nv && cp -n lib*.so.$V /usr/lib/x86_64-linux-gnu/ 2>/dev/null; for l in EGL_nvidia:0 GLX_nvidia:0 GLESv2_nvidia:2; do ln -sf lib${l%:*}.so.$V /usr/lib/x86_64-linux-gnu/lib${l%:*}.so.${l#*:}; done; cd ..
fi
mkdir -p /usr/share/glvnd/egl_vendor.d; echo '{"file_format_version":"1.0.0","ICD":{"library_path":"libEGL_nvidia.so.0"}}' > /usr/share/glvnd/egl_vendor.d/10_nvidia.json; ldconfig
echo LISTO
