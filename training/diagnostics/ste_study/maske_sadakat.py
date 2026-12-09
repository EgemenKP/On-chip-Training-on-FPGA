"""Maske sadakati (04.12; eğitim yok, repo dosyaları DEĞİŞMEZ).
Soru: LMS maskesi karma modda +3,6 (K3) verdi, tam int8'de tutarsız (K4 +1,6 / −0,1). Neden?
Referans: SAF FLOAT ağın gradyanı dW_fp (aynı ağırlıklar W·2^sw, nicemleme yok, softmax-CE). Faz 1'in referansı
D86 maskeli float STE idi, maske etkisini göremezdi.
Aynı int8 ileri geçiş (görüntü G + RTN) üzerinde dört gradyan:
  karma_gms : float STE geri, maske post-GMS aktivasyon (D86)   ~ K0
  karma_lms : float STE geri, maske GMS öncesi LMS değeri        ~ K3
  int_gms   : tam int adım (H._goruntu_adim)                    ~ t200
  int_lms   : tam int adım, LMS maskesi (tam_maske._adim_lms)   ~ K4
Ölçüler (katman başına, batch ortalaması):
  cW_*   : cos(gradyan, dW_fp)
  cE_*   : cos(int E, aynı maskeli karma e)   — yalnızca BP nicemlemesinin kaybı (li > 0)
  z_*    : int E'nin sıfır oranı, D86 maskesinin izin verdiği konumlarda (iki maske için ortak bölge)
Kullanım (training/ içinden): python diagnostics/ste_study/maske_sadakat.py [batch_say] [float]
  float: float eğitilmiş ağırlıklarla taban (int8'e yuvarlanır; ileri_yol_ters.py dönüşümü)"""
import sys, os, math, copy, torch, torch.nn.functional as F
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))  # training/
import hizli_model as H, egit as E
import faz1_sadakat as F1
import tam_maske as TM
from torch.nn.grad import conv2d_input, conv2d_weight

YOLLAR = ("karma_gms", "karma_lms", "int_gms", "int_lms")


def float_geri_maskeli(K, A, s_a, eL, maske):
    """F1.float_geri ile aynı; maske[li] dışarıdan (A[li] için)."""
    L = len(K); e = {L: F1.norm(eL)}; dW = {}
    for li in reversed(range(L)):
        k = K[li]; X = F1.olcekli(A[li], s_a[li]); W = k.W.double()
        dW[li] = conv2d_weight(X, W.shape, e[li + 1], stride=k.s, padding=k.p)
        if li > 0:
            dX = conv2d_input(X.shape, W, e[li + 1], stride=k.s, padding=k.p)
            e[li] = F1.norm(torch.where(maske[li], dX, torch.zeros_like(dX)))
    return e, dW


def float_dW(K, x, y):
    """Saf float ağ: W·2^sw, ReLU, nicemleme yok. Dönüş: dW listesi, argmax."""
    Ws = [(k.W.float() * 2.0 ** k.sw).requires_grad_() for k in K]
    h = x.float()
    for k, W in zip(K, Ws):
        h = F.conv2d(h, W, stride=k.s, padding=k.p)
        if k.relu:
            h = F.relu(h)
    h = h.reshape(len(y), -1)
    return torch.autograd.grad(F.cross_entropy(h, y), Ws), h.argmax(1)


def nokta(K, batchler):
    L = len(K)
    top = {}
    def ekle(k, i, v): top.setdefault(k, torch.zeros(L, dtype=torch.float64))[i] += v
    uyum = []
    for x, y in batchler:
        dW_fp, am_fp = float_dW(K, x, y)
        with torch.no_grad():
            A0, s0 = E.float_to_int8(x)
            Gw, R = {}, {}
            for ad, fn in (("int_gms", TM._ORIJINAL_ADIM), ("int_lms", TM._adim_lms)):
                TM.MASKE = "lms"
                H._GW_KAYIT = []
                R[ad] = fn(copy.deepcopy(K), A0, s0, y, 5)
                Gw[ad] = dict(H._GW_KAYIT); H._GW_KAYIT = None
            _, _, _, M = TM._ileri_lms(K, A0, s0)
            r = R["int_gms"]
            A, s_a = r["A"], r["s_a"]
            assert all(torch.equal(a, b) for a, b in zip(A, R["int_lms"]["A"])), "ileri geçişler farklı"
            N = len(y)
            logit = F1.olcekli(A[L].reshape(N, -1), s_a[L])
            uyum.append((logit.argmax(1) == am_fp).double().mean().item())
            eL = (torch.softmax(logit, 1) - F.one_hot(y, 10).double()).view(N, 10, 1, 1)
            m_gms = {li: A[li] > 0 for li in range(1, L)}
            m_lms = {li: M[li] for li in range(1, L)}
            e_k, dW_k = {}, {}
            e_k["gms"], dW_k["karma_gms"] = float_geri_maskeli(K, A, s_a, eL, m_gms)
            e_k["lms"], dW_k["karma_lms"] = float_geri_maskeli(K, A, s_a, eL, m_lms)
            for li in range(L):
                ref = dW_fp[li].detach()
                ekle("cW_karma_gms", li, F1.cos(dW_k["karma_gms"][li], ref))
                ekle("cW_karma_lms", li, F1.cos(dW_k["karma_lms"][li], ref))
                ekle("cW_int_gms", li, F1.cos(Gw["int_gms"][li], ref))
                ekle("cW_int_lms", li, F1.cos(Gw["int_lms"][li], ref))
                if li > 0:
                    for mk, ad in (("gms", "int_gms"), ("lms", "int_lms")):
                        Ei, se = R[ad]["E"][li], R[ad]["s_e"][li]
                        ekle(f"cE_{mk}", li, F1.cos(F1.olcekli(Ei, se), e_k[mk][li]))
                        izin = m_gms[li]
                        ekle(f"z_{mk}", li, ((Ei == 0) & izin).sum().item() / max(izin.sum().item(), 1))
                    ekle("ek_izin", li, (m_lms[li] & ~m_gms[li]).sum().item() / max(m_gms[li].sum().item(), 1))
    n = len(batchler)
    return {k: v / n for k, v in top.items()}, uyum


if __name__ == "__main__":
    H.GRUP, H.DOYMA, H.YUVARLAMA_AE, H.ALT_YARI = 16, False, "round", "shao"
    H.GUNCELLEME, H.KESIR, H.GORUNTU_G = "kesir", 4, True
    torch.backends.cudnn.allow_tf32 = False; torch.backends.cuda.matmul.allow_tf32 = False
    torch.manual_seed(7)
    yk, _ = E.veri(256, 0, 500)
    it = iter(yk)
    batchler = [tuple(t.to(H.DEV) for t in next(it)) for _ in range(int(sys.argv[1]) if len(sys.argv) > 1 else 8)]
    noktalar = [("başlangıç (tohum 1)", None),
                ("f2_t200_tohum2, 30. epoch (D86 maskesiyle eğitilmiş)", "results/f2_t200_tohum2/durum.pt"),
                ("f2_K4_tam_maske, 30. epoch (LMS maskesiyle eğitilmiş)", "results/f2_K4_tam_maske/durum.pt"),
                ("t200_sifirdan_mu5_k4, 200. epoch", "results/t200_sifirdan_mu5_k4/durum.pt")]
    if len(sys.argv) > 2 and sys.argv[2] == "float":         # float taban (04.12): float eğitilmiş ağırlıklar, int8'e
        noktalar = [("FLOAT xavier_float30_tohum2, 30. epoch (eşi: f2_t200_tohum2)", "results/xavier_float30_tohum2/durum.pt"),
                    ("FLOAT vgg16like_float200, 200. epoch (eşi: t200_sifirdan_mu5_k4)", "results/vgg16like_float200/durum.pt")]
    for ad, yol in noktalar:
        K = E.int_ag_kur("vgg16like", 1)
        if yol:
            d = torch.load(yol, map_location="cpu", weights_only=False)
            if "model" in d:                                    # float ağ → int8, ileri_yol_ters.py ile aynı dönüşüm
                Wf = [v.to(H.DEV).double() for n, v in d["model"].items() if n.endswith(".weight")]
                assert len(Wf) == len(K) and all(k.W.shape == w.shape for k, w in zip(K, Wf))
                for k, w in zip(K, Wf):
                    e = math.ceil(math.log2(w.abs().max().item()))
                    k.W = torch.round(w * 2.0 ** (7 - e)).clamp(-128, 127).long(); k.sw = e - 7
            else:
                for k, (W, sw) in zip(K, d["agirlik"]):
                    k.W, k.sw = W.to(H.DEV), sw
        r, u = nokta(K, batchler)
        L = len(K)
        print(f"\n== {ad}; {len(batchler)} batch × 256; argmax uyumu int↔saf float {sum(u) / len(u):.3f}")
        print("kat | cos(dW, saf float): karma_gms karma_lms int_gms int_lms | cos(int E, karma e): gms  lms "
              "| sıfır E (D86 bölgesi): gms  lms | LMS'in ek izni")
        for i in range(L):
            bp = (f"{r['cE_gms'][i]:6.3f} {r['cE_lms'][i]:6.3f} | {r['z_gms'][i]:5.2f} {r['z_lms'][i]:5.2f} | "
                  f"%{100 * r['ek_izin'][i]:5.1f}") if i > 0 else "     –      – |     –     – |      –"
            print(f"{i + 1:3d} |      {r['cW_karma_gms'][i]:6.3f}    {r['cW_karma_lms'][i]:6.3f}  {r['cW_int_gms'][i]:6.3f}  "
                  f"{r['cW_int_lms'][i]:6.3f} |                      {bp}")
        o = lambda k, b=0: r[k][b:].mean().item()
        print(f"ORT | cW karma_gms {o('cW_karma_gms'):.3f}  karma_lms {o('cW_karma_lms'):.3f}  int_gms {o('cW_int_gms'):.3f}  "
              f"int_lms {o('cW_int_lms'):.3f} | cE gms {o('cE_gms', 1):.3f}  lms {o('cE_lms', 1):.3f} | "
              f"sıfır gms {o('z_gms', 1):.2f}  lms {o('z_lms', 1):.2f} | ek izin %{100 * o('ek_izin', 1):.1f}", flush=True)
