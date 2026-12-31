#!/bin/bash
# baja el código de una confirmación concreta: get.sh SHA
rm -rf /root/codet; mkdir -p /root/codet; curl -sL https://codeload.github.com/natanaeljavierdp-cloud/Video-animado-2/tar.gz/$1 | tar xz -C /root/codet --strip-components=1 --wildcards '*/pordentro21/*'; rm -rf /root/code; mv /root/codet/pordentro21 /root/code; ls /root/code | wc -l
