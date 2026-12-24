#!/bin/bash
/home/user/w/v/bin/python -u "$@" 2>&1 | grep --line-buffered -v "Saved:\|EGL Err\|vulkan\|^$"
