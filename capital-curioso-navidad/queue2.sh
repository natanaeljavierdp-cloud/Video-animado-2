#!/bin/bash
cd "$(dirname "$0")/.."
while [ ! -f out/s_mex.rng ]; do sleep 2; done
src/go.sh s_pr 35.6 42.5; src/go.sh s_rd 44.6 53.7
