#!/bin/bash
cd "$(dirname "$0")/.."
while [ ! -f out/s_rd.rng ]; do sleep 2; done
src/go.sh s_ven2 23.6 28.2
