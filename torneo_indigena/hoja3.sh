# hoja de prueba: un proceso tras otro
q=${Q:-.3}; for n in "$@"; do timeout 300 ./r.sh p3.py $n ${TT:-.12,1.0,2.4} $q ${SP:-10} 2>&1 | grep -E "^[0-9.]+ coloca|monta|Error|error" ; done
