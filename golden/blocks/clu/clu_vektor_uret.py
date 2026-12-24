"""clu_golden'dan tb_clu'nun vektörleri: vectors/vectors.txt.
Satır: a0..a9 s_a y e0..e9 (ondalık; y: doğru sınıfın indisi)."""
import os
import random

from clu_golden import clu_golden

N = 10
genis = [100, -100] + [0] * 8
ornek = [20, 5, 3, 0, -10, 2, 1, 4, 0, -5]
kucuk = [3, 1, 0, -1, 2, 0, 1, -2, 0, 1]
durumlar = [                                       # (a, s_a, y)
    (ornek, 0, 0),                                 # baskın sınıf doğru
    (ornek, 0, 1),                                 # baskın sınıf yanlış
    ([1, -1, 2, 0, -2, 1, 0, -1, 1, 0], -8, 2),    # TEU
    ([5] * N, 0, 0),                               # hepsi eşit
    (kucuk, -7, 1),                                # TEU'nun sınırı
    (kucuk, -6, 1),                                # EPU'nun sınırı
    ([127] * N, 7, 0),
    ([-127] * N, 0, 3),
    (genis, 0, 0),
    (genis, 0, 1),
]
random.seed(42)
for _ in range(30):
    a = [random.randint(-127, 127) for _ in range(N)]
    durumlar.append((a, random.randint(-10, 10), random.randint(0, N - 1)))

yol = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vectors", "vectors.txt")
with open(yol, "w") as f:
    for a, s_a, y in durumlar:
        print(*a, s_a, y, *clu_golden(a, s_a, y), file=f)
print(f"{len(durumlar)} vektör yazıldı: {yol}")
