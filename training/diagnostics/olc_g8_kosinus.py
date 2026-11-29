# =============================================================================
#  olc_g8_kosinus.py — m_u'ya göre g8 (int güncelleme) yönü ne kadar doğru? (25.11; eğitim koşusu değil)
#  Aynı ağırlık + aynı batch: tam int (görüntü G + RTN) yolunun WG'si Gw ve ondan m_u = 2…5 ile üretilen g8,
#  karma koşusunun (FP + BP int8, görüntü G + RTN; float güncellemeyle 20. epoch %54) float dW'siyle kıyaslanır.
#  Böylece FP/BP nicemlemesi iki tarafta aynı; fark yalnızca WG'nin int hesaplanması ve m_u'ya yuvarlanması.
#    cos_Gw : yuvarlamadan önceki WG ile dW
#    cos_gM : m_u = M ile g8 ile dW;  sıf_M : g8'in sıfır oranı
#  Noktalar: tohum 1 başlangıcı, tam int 10. epoch (durum_ep10_yedek.pt), tam int 30. epoch (durum.pt, düz bölge).
#  Kullanım: python olc_g8_kosinus.py [--batch_say 4]
# =============================================================================
import argparse
import copy

import torch
import torch.nn.functional as F

import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # training/ (hizli_model, egit, karma)
import hizli_model as H
from egit import float_to_int8, int_ag_kur, veri
from karma import KarmaAg

MU = (2, 3, 4, 5)


def cos(a, b):
    a, b = a.double().flatten(), b.double().flatten()
    return (a @ b / (a.norm() * b.norm()).clamp(min=1e-300)).item()


def nokta(K0, ag, batchler):
    A = [k for k in K0 if k.W is not None]
    m = KarmaAg(ag, True, gms=True, goruntu=True).to(H.DEV)
    with torch.no_grad():
        for p, k in zip(m.W, A):
            p.copy_(k.W.double().view_as(p) * 2.0 ** k.sw)
    L = len(A)
    top = {key: torch.zeros(L, dtype=torch.float64) for key in ["Gw"] + [f"g{M}" for M in MU] + [f"z{M}" for M in MU]}
    for x, y in batchler:
        H.GORUNTU_G, H._GW_KAYIT, H.KESIR = True, [], 20      # KESIR 20: W bu adımda değişmez (yalnızca Gw kaydı)
        A0, s0 = float_to_int8(x)
        H.egitim_adimi(copy.deepcopy(K0), A0, s0, y, 2)
        Gw = dict(H._GW_KAYIT)
        H.GORUNTU_G, H._GW_KAYIT = False, None
        m.zero_grad()
        F.cross_entropy(m(x), y).backward()
        for i in range(L):
            d = m.W[i].grad.detach().view_as(Gw[i])
            top["Gw"][i] += cos(Gw[i], d)
            for M in MU:
                g8, _ = H.sru_wg(Gw[i], M)
                top[f"g{M}"][i] += cos(g8, d)
                top[f"z{M}"][i] += (g8 == 0).double().mean().item()
    n = len(batchler)
    return {k: v / n for k, v in top.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ag", default="vgg16like")
    ap.add_argument("--batch_say", type=int, default=4)
    a = ap.parse_args()
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cuda.matmul.allow_tf32 = False
    H.YUVARLAMA_AE, H.GUNCELLEME = "round", "kesir"
    torch.manual_seed(7)
    yk, _ = veri(256, isci=0)
    it = iter(yk)
    batchler = [tuple(t.to(H.DEV) for t in next(it)) for _ in range(a.batch_say)]
    noktalar = [("başlangıç (tohum 1)", None),
                ("tam int 10. epoch", "results/l_tamint_goruntu_G_round/durum_ep10_yedek.pt"),
                ("tam int 30. epoch (düz bölge)", "results/l_tamint_goruntu_G_round/durum.pt")]
    for ad, yol in noktalar:
        K = int_ag_kur(a.ag, 1)
        if yol:
            d = torch.load(yol, map_location="cpu", weights_only=False)
            for k, (W, sw) in zip(K, d["agirlik"]):
                if W is not None:
                    k.W, k.sw = W.to(H.DEV), sw
        r = nokta(K, a.ag, batchler)
        print(f"\n== {ad}; {a.batch_say} batch × 256")
        print("kat  cos_Gw  " + "  ".join(f"cos_g{M}" for M in MU) + "   " + "  ".join(f"sıf_{M}" for M in MU))
        for i in range(len(r["Gw"])):
            print(f"{i + 1:3d}  {r['Gw'][i]:6.3f}  " + "  ".join(f"{r[f'g{M}'][i]:6.3f}" for M in MU) + "   "
                  + "  ".join(f"{r[f'z{M}'][i]:5.2f}" for M in MU))
        print("ort  " + f"{r['Gw'].mean():6.3f}  " + "  ".join(f"{r[f'g{M}'].mean():6.3f}" for M in MU) + "   "
              + "  ".join(f"{r[f'z{M}'].mean():5.2f}" for M in MU))


if __name__ == "__main__":
    main()
