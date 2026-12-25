#!/bin/bash
cd "$(dirname "$0")/.."
while [ ! -f out/s_santa.rng ]; do sleep 2; done
src/go.sh s_col 17.0 21.9; src/go.sh s_ven1 22.4 24.1; src/go.sh s_ven2 23.6 28.2; src/go.sh s_mex 28.9 34.9
