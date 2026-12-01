#!/bin/bash
# render list of times each in own process
for t in "$@"; do TT=$t python3 testframes.py 2>&1 | grep "^T "; done
