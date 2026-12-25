#!/bin/bash
cd "$(dirname "$0")/.."
while [ ! -f out/scenes.ok ];do sleep 3;done
src/comp.sh 2 4 3 5
