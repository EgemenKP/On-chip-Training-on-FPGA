"""Faz 1 (plan docs/plans/2026-11-27-egitim-yolu-olcum.md): tek adım gradyan sadakati, eğitim yok.
Aynı int8 ileri geçiş (H._goruntu_ileri, eğitimdeki) üzerinde:
  ref  : float STE geri geçişi (softmax-CE → float BP, ReLU maskesi int aktivasyondan) → e_ref, dW_ref
  int  : eğitimdeki tam int adım (CLU → SRU'lu BP → int WG → g8)
  B    : float BP ama int CLU hatasından başlar (BP nicemlemesini CLU'dan ayırmak için)
Kosinüs batch boyunca düzleştirilmiş, görüntü başına üsler (s_a, s_e) uygulanmış. Ağırlık değişmez (deepcopy).
Sağlamalar: (a) float dW, int E'lerden hesaplanınca int Gw ile cos ≈ 1; (b) float logit argmax'ı int argmax'ıyla aynı."""
import sys, copy, torch, torch.nn.functional as F
from torch.nn.grad import conv2d_input, conv2d_weight
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); import hizli_model as H, egit as E

def cos(a, b):
    a, b = a.double().flatten(), b.double().flatten()
    return (a @ b / (a.norm() * b.norm()).clamp(min=1e-300)).item()

def olcekli(T, us):                       # int tensör × 2^us (görüntü başına)
    return T.double() * torch.pow(2.0, us.double()).view(-1, *[1] * (T.dim() - 1))

def norm(t):                              # katman başına tek sabit: kosinüsü değiştirmez, taşmayı önler
    m = t.abs().max()
    return t / m if m > 0 else t

def float_geri(K, A, s_a, eL):
    """eL (N,10,1,1) float çıkış hatasından STE geri geçişi. Dönüş: e[l] (katman l'nin çıkış hatası), dW[l]."""
    L = len(K); e = {L: norm(eL)}; dW = {}
    for li in reversed(range(L)):
        k = K[li]; X = olcekli(A[li], s_a[li]); W = k.W.double()
        dW[li] = conv2d_weight(X, W.shape, e[li + 1], stride=k.s, padding=k.p)
        if li > 0:
            dX = conv2d_input(X.shape, W, e[li + 1], stride=k.s, padding=k.p)
            e[li] = norm(torch.where(A[li] > 0, dX, torch.zeros_like(dX)))
    return e, dW

def nokta(K, batchler, MU=(3, 4, 5)):
    L = len(K)
    top = {}
    def ekle(k, i, v): top.setdefault(k, torch.zeros(L + 1, dtype=torch.float64))[i] += v
    saglik = []
    for x, y in batchler:
        A0, s0 = E.float_to_int8(x)
        H._GW_KAYIT = []
        r = H._goruntu_adim(copy.deepcopy(K), A0, s0, y, 5)     # kopya: K değişmez
        Gw = dict(H._GW_KAYIT); H._GW_KAYIT = None
        A, s_a, Ei, s_e = r["A"], r["s_a"], r["E"], r["s_e"]
        N = len(y)
        logit = olcekli(A[L].reshape(N, -1), s_a[L])
        p = torch.softmax(logit, 1)
        eL_ref = (p - F.one_hot(y, 10).double()).view(N, 10, 1, 1)
        e_ref, dW_ref = float_geri(K, A, s_a, eL_ref)
        eL_int = olcekli(Ei[L], s_e[L])
        e_B, dW_B = float_geri(K, A, s_a, eL_int)
        # sağlama (b): argmax aynı mı; (a): int E'lerden float dW = int Gw ?
        saglik.append(("argmax", (logit.argmax(1) == A[L].reshape(N, -1).argmax(1)).double().mean().item()))
        olu = (Ei[L].reshape(N, -1) == 0).all(1).double().mean().item()
        ekle("olu_gor", L, olu)
        ekle("S2_clu", L, cos(eL_int, eL_ref))
        for li in range(L):
            k = K[li]
            # katman li'nin girişindeki hata E[li] (li>0); çıkış hatası E[li+1]
            if li > 0:
                ekle("S3_kum", li, cos(olcekli(Ei[li], s_e[li]), e_ref[li]))     # CLU+BP birikimli
                ekle("S3_yalniz", li, cos(olcekli(Ei[li], s_e[li]), e_B[li]))    # yalnızca BP nicemlemesi
                ekle("CLU_yayilim", li, cos(e_B[li], e_ref[li]))                 # yalnızca CLU'nun yayılan etkisi
            X = olcekli(A[li], s_a[li])
            dW_int_E = conv2d_weight(X, k.W.shape, olcekli(Ei[li + 1], s_e[li + 1]), stride=k.s, padding=k.p)
            ekle("saglama_Gw", li, cos(Gw[li], dW_int_E))
            ekle("S4_Gw", li, cos(Gw[li], dW_ref[li]))
            for M in MU:
                g8, _ = H.sru_wg(Gw[li], M)
                ekle(f"S5_g{M}", li, cos(g8, dW_ref[li]))
                ekle(f"S5y_g{M}", li, cos(g8, Gw[li]))                            # yalnızca g8 yuvarlaması
                ekle(f"z{M}", li, (g8 == 0).double().mean().item())
    n = len(batchler)
    return {k: v / n for k, v in top.items()}, saglik

if __name__ == "__main__":
    H.GRUP, H.DOYMA, H.YUVARLAMA_AE, H.ALT_YARI = 16, False, "round", "shao"
    H.GUNCELLEME, H.KESIR, H.GORUNTU_G = "kesir", 4, True
    torch.backends.cudnn.allow_tf32 = False; torch.backends.cuda.matmul.allow_tf32 = False
    torch.manual_seed(7)
    yk, _ = E.veri(256, 0, 500)
    it = iter(yk)
    batchler = [tuple(t.to(H.DEV) for t in next(it)) for _ in range(int(sys.argv[1]) if len(sys.argv) > 1 else 4)]
    for ad, yol in [("başlangıç (tohum 1)", None), ("t200 son (200. epoch)", "results/t200_sifirdan_mu5_k4/durum.pt")]:
        K = E.int_ag_kur("vgg16like", 1)
        if yol:
            d = torch.load(yol, map_location="cpu", weights_only=False)
            for k, (W, sw) in zip(K, d["agirlik"]):
                k.W, k.sw = W.to(H.DEV), sw
        with torch.no_grad():
            r, s = nokta(K, batchler)
        L = len(K)
        print(f"\n== {ad}; {len(batchler)} batch × 256; argmax uyumu {min(v for _, v in s):.4f}; "
              f"ölü görüntü %{100 * r['olu_gor'][L]:.1f}; S2 cos(CLU e, softmax-CE) {r['S2_clu'][L]:.3f}")
        print("kat  S3kum  S3yal  CLUyay  sağl  S4_Gw  S5_g3  S5_g4  S5_g5  g3/Gw  g5/Gw  sıf3  sıf5")
        for i in range(L):
            g = lambda k: r[k][i] if (k.startswith("S3") or k == "CLU_yayilim") and i == 0 else r[k][i]
            s3k = f"{r['S3_kum'][i]:6.3f}" if i > 0 else "    – "
            s3y = f"{r['S3_yalniz'][i]:6.3f}" if i > 0 else "    – "
            cy = f"{r['CLU_yayilim'][i]:6.3f}" if i > 0 else "    – "
            print(f"{i + 1:3d} {s3k} {s3y} {cy}  {r['saglama_Gw'][i]:5.3f} {r['S4_Gw'][i]:6.3f} {r['S5_g3'][i]:6.3f} "
                  f"{r['S5_g4'][i]:6.3f} {r['S5_g5'][i]:6.3f} {r['S5y_g3'][i]:6.3f} {r['S5y_g5'][i]:6.3f} "
                  f"{r['z3'][i]:5.2f} {r['z5'][i]:5.2f}")
        ort = lambda k, bas=0: r[k][bas:L].mean().item()
        print(f"ORT  S3kum {ort('S3_kum', 1):.3f}  S3yal {ort('S3_yalniz', 1):.3f}  CLUyay {ort('CLU_yayilim', 1):.3f}  "
              f"sağl {ort('saglama_Gw'):.4f}  S4 {ort('S4_Gw'):.3f}  S5 g3/g4/g5 {ort('S5_g3'):.3f}/{ort('S5_g4'):.3f}/"
              f"{ort('S5_g5'):.3f}  sıf3/5 {ort('z3'):.2f}/{ort('z5'):.2f}", flush=True)
