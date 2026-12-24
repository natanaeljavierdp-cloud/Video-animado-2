#!/bin/bash
/home/user/w/v/bin/python "$@" 2>&1 | grep -v "Saved:\|EGL Err\|vulkan\|^$"
