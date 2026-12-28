"""Momentos en que aparece cada bloque (compartido por imagen y sonido)."""
from timing import T
N_BLOCKS = 10
_a, _b = T["s4"] + .55, T["ponerle"] - .55
BLOCK_T = [_a + (_b - _a) * (i / (N_BLOCKS - 1)) for i in range(N_BLOCKS)]
ROW_T = [T["s6"] + .65 + i * .30 for i in range(12)]
