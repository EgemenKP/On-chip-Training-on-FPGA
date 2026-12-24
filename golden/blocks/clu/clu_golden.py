"""CLU'nun (Cross-Entropy Loss Unit) bit-exact modeli: Shao Alg. 2 + Fig. 7, kararlar D1-D9 ve D60.

  s_a > -7 : EPU, g_i = 2^max(0, x_i - (max x - 10)) - 1,  x_i = (a_i * 184 >> 7) * 2^s_a
  s_a <= -7: TEU, g_i = 2^(1 - 2 s_a) + a_i * 2^(1 - s_a) + a_i^2
  e = (g / toplam) - onehot(y), 11 bit kesirle; sonunda 4 bit kaydırma ve ±127 doyma
"""

S_A_EN_KUCUK, S_A_EN_BUYUK = -22, 38      # RTL'in 48 bitlik ara değerleri bu aralığın dışında taşar


def epu(a, s_a):
    x = (a * 184) >> 7                    # D4: log2(e) ~ 184 / 2^7 (Fig. 7'deki sabit)
    return x << s_a if s_a >= 0 else x >> -s_a       # D2: iki yönlü kaydırma


def teu(a, s_a):
    return (1 << (1 - 2 * s_a)) + a * (1 << (1 - s_a)) + a * a


def clu_golden(a, s_a, y):
    """a: int8 aktivasyonlar, s_a: ölçek üssü, y: doğru sınıfın indisi. Dönüş: int8 hatalar."""
    assert S_A_EN_KUCUK <= s_a <= S_A_EN_BUYUK, f"s_a = {s_a}: RTL'in aralığı dışında"
    if s_a > -7:
        x = [epu(v, s_a) for v in a]
        ofset = max(x) - 10
        g = [(1 << max(0, v - ofset)) - 1 for v in x]             # D1: -1 dahil
    else:
        g = [teu(v, s_a) for v in a]
    toplam = sum(g)
    p = [(v << 11) // toplam for v in g]                          # D7: kesmeli bölme
    p[y] -= sum(p)
    return [max(-127, min(127, (v + 8) >> 4)) for v in p]         # D5, D9, D60: en yakına, ±127
