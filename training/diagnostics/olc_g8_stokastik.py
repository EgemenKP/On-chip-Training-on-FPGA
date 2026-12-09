# =============================================================================
#  olc_g8_stokastik.py — g8 yuvarlaması: Shao Alg. 1 (pseudo-stochastic) ↔ gerçek stokastik (04.12; eğitim koşusu değil)
#  Soru: Alg. 1'de m < 2^(bp/2) olan küçük gradyanlar hep 0'a gider; gerçek stokastik yuvarlama (SR) onları
#  m/2^bp olasılıkla ±1 yapar (yansız). Ana modelde (görüntü G + RTN + kesir 4) bu fark ölçülebilir mi?
#  Aynı ağırlık + aynı batch: tam int yolunun Gw'si, ondan m_u = 3/4/5 ile Alg. 1 g8 (sru_wg) ve aynı G ile SR g8;
#  referans karma koşusunun float dW'si (olc_g8_kosinus.py ile aynı kurgu). hizli_model DEĞİŞMEZ; SR burada hesaplanır
#  (hizli_model._guncelle "sr" koluyla aynı formül, G sru_wg'den).
#    cos1_*  : tek adım kosinüsü g8 ↔ dW (batch ortalaması; SR için R çekiliş ortalaması)
#    cosT_*  : birikmiş kosinüs  Σ_b g8_b·2^G_b ↔ Σ_b dW_b  (kesir birikiminin yaklaşığı: ağırlık sabit)
#    sıf_*   : g8'in sıfır oranı;  kayıp: Alg. 1'de 0'a giden elemanların Σ|Gw| içindeki payı
#  Noktalar: tohum 1 başlangıcı; f2_t200_tohum2 30. epoch (m_u 5 bölgesi); t200_sifirdan_mu5_k4 200. epoch (m_u 3 bölgesi).
#  Kullanım (training/ içinden): python diagnostics/olc_g8_stokastik.py [--batch_say 8] [--R 4]
# =============================================================================
import argparse
import copy

import torch
import torch.nn.functional as F

import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # training/
import hizli_model as H
from egit import float_to_int8, int_ag_kur, veri
from karma import KarmaAg

MU = (3, 4, 5)


def cos(a, b):
    a, b = a.double().flatten(), b.double().flatten()
    return (a @ b / (a.norm() * b.norm()).clamp(min=1e-300)).item()


def sr_g8(Gw, G, M, gen):
    g = Gw.double() / 2.0 ** G
    u = torch.rand(g.shape, generator=gen, device=g.device, dtype=torch.float64)
    return (torch.floor(g.abs() + u) * torch.sign(g)).clamp(-(2 ** M - 1), 2 ** M - 1)


def nokta(K0, ag, batchler, R):
    A = [k for k in K0 if k.W is not None]
    m = KarmaAg(ag, True, gms=True, goruntu=True).to(H.DEV)
    with torch.no_grad():
        for p, k in zip(m.W, A):
            p.copy_(k.W.double().view_as(p) * 2.0 ** k.sw)
    L = len(A)
    gen = torch.Generator(device=H.DEV).manual_seed(11)
    anahtar = [f"{t}{M}" for M in MU for t in ("c1a", "c1s", "za", "zs", "kayip")]
    top = {key: torch.zeros(L, dtype=torch.float64) for key in anahtar}
    bir = {}                                                   # birikmiş toplamlar (katman, tür, M)
    for x, y in batchler:
        H.GORUNTU_G, H._GW_KAYIT, H.KESIR = True, [], 20      # KESIR 20: W bu adımda değişmez (yalnızca Gw kaydı)
        A0, s0 = float_to_int8(x)
        H.egitim_adimi(copy.deepcopy(K0), A0, s0, y, 5)
        Gw = dict(H._GW_KAYIT)
        H.GORUNTU_G, H._GW_KAYIT = False, None
        m.zero_grad()
        F.cross_entropy(m(x), y).backward()
        for i in range(L):
            d = m.W[i].grad.detach().view_as(Gw[i]).double()
            bir[(i, "d")] = bir.get((i, "d"), 0) + d
            mutlak = Gw[i].double().abs()
            for M in MU:
                g8, G = H.sru_wg(Gw[i], M)
                top[f"c1a{M}"][i] += cos(g8, d)
                top[f"za{M}"][i] += (g8 == 0).double().mean().item()
                top[f"kayip{M}"][i] += (mutlak[g8 == 0].sum() / mutlak.sum().clamp(min=1e-300)).item()
                bir[(i, "a", M)] = bir.get((i, "a", M), 0) + g8.double() * 2.0 ** G
                c1s = zs = 0.0
                for _ in range(R):
                    s = sr_g8(Gw[i], G, M, gen)
                    c1s += cos(s, d) / R
                    zs += (s == 0).double().mean().item() / R
                    bir[(i, "s", M)] = bir.get((i, "s", M), 0) + s * 2.0 ** G / R
                top[f"c1s{M}"][i] += c1s
                top[f"zs{M}"][i] += zs
    n = len(batchler)
    r = {k: v / n for k, v in top.items()}
    for M in MU:
        r[f"cTa{M}"] = torch.tensor([cos(bir[(i, "a", M)], bir[(i, "d")]) for i in range(L)])
        r[f"cTs{M}"] = torch.tensor([cos(bir[(i, "s", M)], bir[(i, "d")]) for i in range(L)])
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ag", default="vgg16like")
    ap.add_argument("--batch_say", type=int, default=8)
    ap.add_argument("--R", type=int, default=4, help="SR çekiliş sayısı (batch başına)")
    a = ap.parse_args()
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cuda.matmul.allow_tf32 = False
    H.YUVARLAMA_AE, H.GUNCELLEME = "round", "kesir"
    torch.manual_seed(7)
    yk, _ = veri(256, isci=0)
    it = iter(yk)
    batchler = [tuple(t.to(H.DEV) for t in next(it)) for _ in range(a.batch_say)]
    noktalar = [("başlangıç (tohum 1)", None),
                ("f2_t200_tohum2, 30. epoch (m_u 5 bölgesi)", "results/f2_t200_tohum2/durum.pt"),
                ("t200_sifirdan_mu5_k4, 200. epoch (m_u 3 bölgesi)", "results/t200_sifirdan_mu5_k4/durum.pt")]
    for ad, yol in noktalar:
        K = int_ag_kur(a.ag, 1)
        if yol:
            d = torch.load(yol, map_location="cpu", weights_only=False)
            for k, (W, sw) in zip(K, d["agirlik"]):
                if W is not None:
                    k.W, k.sw = W.to(H.DEV), sw
        r = nokta(K, a.ag, batchler, a.R)
        print(f"\n== {ad}; {a.batch_say} batch × 256, SR R={a.R}")
        print("katman ortalaması:")
        print(" m_u  cos1_alg1 cos1_sr   cosT_alg1 cosT_sr   sıf_alg1 sıf_sr  kayıp_alg1")
        for M in MU:
            print(f"  {M}    {r[f'c1a{M}'].mean():6.3f}   {r[f'c1s{M}'].mean():6.3f}     {r[f'cTa{M}'].mean():6.3f}   "
                  f"{r[f'cTs{M}'].mean():6.3f}     {r[f'za{M}'].mean():5.2f}   {r[f'zs{M}'].mean():5.2f}   {r[f'kayip{M}'].mean():5.3f}")
        print("katman başına (cosT_alg1 / cosT_sr | sıf_alg1 / sıf_sr):")
        print("kat  " + "   ".join(f"m_u{M}: cosT a/s   sıf a/s " for M in MU))
        for i in range(len(r["cTa3"])):
            print(f"{i + 1:3d}  " + "   ".join(f"     {r[f'cTa{M}'][i]:5.3f}/{r[f'cTs{M}'][i]:5.3f}  {r[f'za{M}'][i]:4.2f}/{r[f'zs{M}'][i]:4.2f}"
                                          for M in MU))


if __name__ == "__main__":
    main()
