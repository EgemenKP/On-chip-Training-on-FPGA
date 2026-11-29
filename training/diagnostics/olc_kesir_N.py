# =============================================================================
#  olc_kesir_N.py — --guncelleme kesir için alt bit sayısı N'yi ölçerek bulmak (25.11; eğitim koşusu değil)
#  Ölçüt: int güncellemesinin float birimindeki büyüklüğü, karma (FP+BP int8, görüntü G + RTN) koşusunun float SGD
#  güncellemesine (lr 0.01, momentum 0.9; 20. epoch'ta %54) eşit olsun. Kesir N ile int adımı = g8 · 2^(sw − N).
#  İki bağımsız yol, katman başına N = log2(int / float):
#    Yol 1 (tek nokta): aynı ağırlık (tohum 1 int başlangıcı) + aynı batch'ler. int: ||g8||·2^sw; float: lr·||dW||
#           (momentumsuz ilk adım). Momentum kalıcı durumda tutarlı bileşeni en çok 1/(1−0.9) = 10 kat büyütür:
#           N aralığı [N_mom_yok − log2(10), N_mom_yok].
#    Yol 2 (gerçek yörünge): aynı başlangıç + aynı batch sırası, T adım. float: gerçek SGD+momentum; int: kesir N0 ile
#           güncellenen ağ, uygulanan g8 = −ΔWk. (a) adım başı ort. ||Δ||, (b) net yer değiştirme ||Σ Δ||.
#  Kullanım: python olc_kesir_N.py [--adim 196] [--batch_say 4] [--N0 7]
# =============================================================================
import argparse
import copy
import math

import torch
import torch.nn.functional as F

import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # training/ (hizli_model, egit, karma)
import hizli_model as H
from egit import float_to_int8, int_ag_kur, veri
from karma import KarmaAg


def karma_kur(K, ag):
    m = KarmaAg(ag, True, gms=True, goruntu=True).to(H.DEV)
    A = [k for k in K if k.W is not None]
    with torch.no_grad():
        for p, k in zip(m.W, A):
            p.copy_(k.W.double().view_as(p) * 2.0 ** k.sw)
    return m, A


def int_adim(K, A, x, y, mu):
    """Bir int adımı (kesir); dönüş: katman başına uygulanan g8 (float biriminde, = −ΔWk · 2^(sw − N))."""
    once = [k.Wk.clone() if getattr(k, "Wk", None) is not None else k.W.long() << H.KESIR for k in A]
    A0, s0 = float_to_int8(x)
    H.egitim_adimi(K, A0, s0, y, mu)
    return [(o - k.Wk).double() * 2.0 ** k.sw for o, k in zip(once, A)]     # 2^-N'siz: N = 0'daki adım


def float_grad(m, x, y):
    m.zero_grad()
    F.cross_entropy(m(x), y).backward()
    return [p.grad.detach().double().clone() for p in m.W]


def yaz(baslik, int_n, flt_n):
    N = [math.log2(a / b) for a, b in zip(int_n, flt_n)]
    print(baslik)
    print("  katman N: " + " ".join(f"{i + 1}:{n:.2f}" for i, n in enumerate(N)))
    s = sorted(N)
    print(f"  medyan {s[len(s) // 2]:.2f}, en az {s[0]:.2f}, en çok {s[-1]:.2f}, "
          f"geometrik ort. (toplam norm) {math.log2(sum(int_n) / sum(flt_n)):.2f}")
    return N


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ag", default="vgg16like")
    ap.add_argument("--adim", type=int, default=196)
    ap.add_argument("--batch_say", type=int, default=4)
    ap.add_argument("--N0", type=int, default=7)
    ap.add_argument("--mu", type=int, default=2)
    a = ap.parse_args()
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cuda.matmul.allow_tf32 = False
    H.YUVARLAMA_AE, H.GUNCELLEME = "round", "kesir"
    lr = 0.01

    # ---- Yol 1: tek nokta (ağırlıklar donuk: KESIR 20, W değişmez) ----
    H.KESIR = 20
    K0 = int_ag_kur(a.ag, 1)
    m, A = karma_kur(K0, a.ag)
    torch.manual_seed(7)
    yk, _ = veri(256, isci=0)
    it = iter(yk)
    ti = torch.zeros(len(A), dtype=torch.float64); tf = torch.zeros_like(ti)
    for _ in range(a.batch_say):
        x, y = next(it)
        x, y = x.to(H.DEV), y.to(H.DEV)
        H.GORUNTU_G = True
        K = copy.deepcopy(K0)
        g = int_adim(K, [k for k in K if k.W is not None], x, y, a.mu)
        H.GORUNTU_G = False
        d = float_grad(m, x, y)
        ti += torch.tensor([v.norm().item() for v in g]); tf += torch.tensor([lr * v.norm().item() for v in d])
    N1 = yaz(f"== Yol 1: tek nokta, {a.batch_say} batch, momentumsuz float adım", ti.tolist(), tf.tolist())
    print(f"  momentum (×10 tutarlı) varsayılırsa: her değerden {math.log2(10):.2f} çıkar")

    # ---- Yol 2: gerçek yörünge ----
    H.KESIR = a.N0
    K = int_ag_kur(a.ag, 1)
    m, A = karma_kur(K, a.ag)
    opt = torch.optim.SGD(m.parameters(), lr, momentum=0.9)
    w0 = [p.detach().double().clone() for p in m.W]
    Ai = [k for k in K if k.W is not None]
    toplam_i = [torch.zeros_like(w) for w in w0]
    adim_i = torch.zeros(len(A), dtype=torch.float64); adim_f = torch.zeros_like(adim_i)
    torch.manual_seed(11)
    yk, _ = veri(256, isci=2)
    t = 0
    for x, y in yk:
        if t == a.adim:
            break
        x, y = x.to(H.DEV), y.to(H.DEV)
        H.GORUNTU_G = True
        g = int_adim(K, Ai, x, y, a.mu)
        H.GORUNTU_G = False
        for j, v in enumerate(g):
            toplam_i[j] += v.view_as(toplam_i[j]); adim_i[j] += v.norm().item()
        once = [p.detach().double().clone() for p in m.W]
        opt.zero_grad(); F.cross_entropy(m(x), y).backward(); opt.step()
        for j, p in enumerate(m.W):
            adim_f[j] += (p.detach().double() - once[j]).norm().item()
        t += 1
    net_f = [(p.detach().double() - w).norm().item() for p, w in zip(m.W, w0)]
    net_i = [v.norm().item() for v in toplam_i]
    N2a = yaz(f"== Yol 2a: gerçek yörünge, {t} adım, adım başı ort. ||Δ|| (float momentumlu)", adim_i.tolist(), adim_f.tolist())
    N2b = yaz(f"== Yol 2b: gerçek yörünge, {t} adım, net yer değiştirme ||ΣΔ||", net_i, net_f)
    print("  tutarlılık |ΣΔ|/Σ|Δ|  int: " + " ".join(f"{a_ / b:.3f}" for a_, b in zip(net_i, adim_i.tolist())))
    print("                      float: " + " ".join(f"{a_ / b:.3f}" for a_, b in zip(net_f, adim_f.tolist())))


if __name__ == "__main__":
    main()
