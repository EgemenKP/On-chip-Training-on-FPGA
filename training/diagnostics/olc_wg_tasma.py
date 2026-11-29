# =============================================================================
#  olc_wg_tasma.py — WG'nin int32 birikimi batch 256'da taşıyor mu? (öğrenme etabı, aday 3; 23.11 gece)
#  hizli_model.conv_wg int32'de sarar (donanım gibi, D21/D89). Burada aynı WG float64'te tam hesaplanır
#  (|toplam| < 2^53) ve katman başına karşılaştırılır. Eğitim yok; ağırlıklar başlangıç ve 200. epoch.
#  Kullanım: python olc_wg_tasma.py [--batch_sayisi 2]
# =============================================================================
import argparse
import os

import torch

import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # training/ (hizli_model, egit, karma)
import hizli_model as H
from egit import float_to_int8, int_ag_kur, veri

_ORJ = H.conv_wg
KAYIT = []


def conv_wg_olcen(X, E, s, p):
    G32 = _ORJ(X, E, s, p)
    N, Co, Ho, Wo = E.shape
    cols, _, _ = H.im2col(X, s, p)
    Ecol = E.permute(0, 2, 3, 1).reshape(N * Ho * Wo, Co).double()
    G64 = (Ecol.t() @ cols.double()).round().long().view(Co, X.shape[1], 3, 3)
    KAYIT.append(((G32 != G64).sum().item(), G64.numel(), G64.abs().max().item()))
    return G32


def olc(K, yuk, n, ad):
    H.conv_wg = conv_wg_olcen
    sonuc = {}
    for b, (x, y) in enumerate(yuk):
        if b >= n:
            break
        KAYIT.clear()
        Wyedek = [k.W.clone() if k.W is not None else None for k in K]
        A0, s0 = float_to_int8(x.to(H.DEV))
        H.egitim_adimi(K, A0, s0, y.to(H.DEV), 2)
        for k, W in zip(K, Wyedek):
            k.W = W
        katman = len(KAYIT)                                   # BP sırası: son katmandan ilke
        for i, (fark, top, mx) in enumerate(KAYIT):
            li = katman - i
            f, t, m = sonuc.get(li, (0, 0, 0))
            sonuc[li] = (f + fark, t + top, max(m, mx))
    H.conv_wg = _ORJ
    print(f"== {ad}: {n} batch × {yuk.batch_size}")
    print("katman  sarmış eleman  oran      en büyük |G| (int64)   int32 sınırı 2^31 = 2147483648")
    for li in sorted(sonuc):
        f, t, m = sonuc[li]
        print(f"{li:6d}  {f:13d}  {f / t:8.5f}  {m:22d}  {'TAŞIYOR' if m >= 2 ** 31 else ''}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch_sayisi", type=int, default=2)
    ap.add_argument("--batch", type=int, default=256)
    a = ap.parse_args()
    torch.manual_seed(3)
    yuk, _ = veri(a.batch, isci=0)
    K = int_ag_kur("vgg16like", 1)
    olc(K, yuk, a.batch_sayisi, "başlangıç (tohum 1)")
    yol = os.path.join("results", "vgg16like_int", "durum.pt")
    if os.path.exists(yol):
        d = torch.load(yol, map_location="cpu", weights_only=False)
        for k, (W, sw) in zip(K, d["agirlik"]):
            if W is not None:
                k.W, k.sw = W.to(H.DEV), sw
        olc(K, yuk, a.batch_sayisi, f"{yol} (epoch {d['epoch']})")


if __name__ == "__main__":
    main()
