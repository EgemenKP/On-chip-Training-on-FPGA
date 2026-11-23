# =============================================================================
#  kontrol_goruntu_int.py — hizli_model'in GORUNTU_G yolu (görüntü başına G, tam int; 24.11) doğru mu?
#  Batch'teki her görüntünün aktivasyonları, hataları ve üsleri, o görüntünün TEK BAŞINA standart (golden'la bit bit)
#  yoldan geçmiş hâliyle aynı olmalı; WG ise tek tek WG'lerin ortak üsse hizalanmış toplamı olmalı.
#  Kullanım: python kontrol_goruntu_int.py
# =============================================================================
import copy
import sys

import torch

import hizli_model as H
from egit import float_to_int8, int_ag_kur

SONUC = []


def rapor(ad, ok, ek=""):
    SONUC.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {ad} {ek}", flush=True)


def test_clu_goruntu():
    torch.manual_seed(1)
    a = torch.randint(-128, 128, (40, 10), device=H.DEV)
    s = torch.randint(-12, 4, (40,), device=H.DEV)
    y = torch.randint(0, 10, (40,), device=H.DEV)
    e = H.clu_goruntu(a, s, y)
    ok = all(torch.equal(e[n:n + 1], H.clu(a[n:n + 1], int(s[n]), y[n:n + 1])) for n in range(40))
    rapor("test_clu_goruntu (s -12…3, iki dal)", ok)


def test_adim(N=3):
    torch.manual_seed(2)
    K0 = int_ag_kur("vgg16like", 1)
    x = torch.randn(N, 3, 32, 32, device=H.DEV)
    x[1] *= 0.05                                              # görüntü üsleri belirgin farklı olsun (hizalama sınansın)
    y = torch.randint(0, 10, (N,), device=H.DEV)
    A0, s0 = float_to_int8(x)
    L = len(K0)
    # batch, görüntü başına G
    H.GORUNTU_G, H._GW_KAYIT = True, []
    Kb = copy.deepcopy(K0)
    rb = H.egitim_adimi(Kb, A0, s0, y, 2)
    Gw_b = {li: g for li, g in H._GW_KAYIT}
    H.GORUNTU_G = False
    ok_a = ok_e = ok_s = True
    tek = []
    for n in range(N):
        H._GW_KAYIT = []
        r = H.egitim_adimi(copy.deepcopy(K0), A0[n:n + 1], s0, y[n:n + 1], 2)
        se = {L: 0}
        for li in range(L - 1, 0, -1):
            se[li] = se[li + 1] + K0[li].sw + r["G_geri"][("BP", li + 1)]
        tek.append((r, se, {li: g for li, g in H._GW_KAYIT}))
        for l in range(1, L + 1):
            ok_a &= torch.equal(rb["A"][l][n:n + 1], r["A"][l]) and int(rb["s_a"][l][n]) == r["s_a"][l]
            ok_e &= torch.equal(rb["E"][l][n:n + 1], r["E"][l])
        for l in range(1, L):
            ok_s &= int(rb["s_e"][l][n]) == se[l]
    ok_w = True
    for li in range(L):
        t = [tek[n][0]["s_a"][li] + tek[n][1][li + 1] for n in range(N)]
        tmin = min(t)
        beklenen = sum(tek[n][2][li] << (t[n] - tmin) for n in range(N))
        ok_w &= torch.equal(Gw_b[li], beklenen)
    H._GW_KAYIT = None
    fark = sum(len(set(t.tolist())) > 1 for t in rb["s_a"])
    rapor(f"test_adim aktivasyon + s_a (N={N}; üsleri farklı katman {fark}/{L + 1})", ok_a and fark > L // 2)
    rapor(f"test_adim hata (N={N})", ok_e)
    rapor(f"test_adim hata üsleri s_e (N={N})", ok_s)
    rapor(f"test_adim WG hizalı toplam (N={N})", ok_w)


if __name__ == "__main__":
    test_clu_goruntu()
    test_adim()
    print(f"OZET: {sum(SONUC)}/{len(SONUC)} PASS")
    sys.exit(0 if all(SONUC) else 1)
