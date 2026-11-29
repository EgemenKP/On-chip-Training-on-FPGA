"""Tam int8 maske kolu (28.11, yalnızca teşhis; repo dosyaları DEĞİŞMEZ).
t200 (--mod int --goruntu_G --ae round --guncelleme kesir --mu 5 --kesir 4) ile tek fark: BP'nin ReLU-geri maskesi
GMS'ten geçmiş aktivasyondan (X > 0, D86) değil, GMS öncesi LMS değerinden (c8 > 0; D78'e göre tamponda duran değer).
İleri geçiş, CLU, SRU, WG, güncelleme birebir aynı (ileri geçiş orijinal H.sru_goruntu ile; LMS yalnızca maske için
ayrıca hesaplanır).
  python tam_maske.py test                 → bit-exact sağlama (MASKE=gms ↔ H._goruntu_adim) + maske farkı kapısı
  python tam_maske.py calistir <egit args> → H._goruntu_adim yerine _adim_lms (MASKE=lms) ile egit.main()
Çalışma dizini training/ olmalı (run çıktıları results/ altına)."""
import sys, os, copy, torch, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))  # training/
import hizli_model as H

MASKE = "lms"
_ORIJINAL_ADIM = H._goruntu_adim


def lms_pozitif(Y, hedef=7):
    """H.sru_goruntu'nun LMS kısmının birebir kopyası; dönüş c8 > 0 (Y ile aynı şekil)."""
    N, C = Y.shape[0], Y.shape[1]
    g = H.GRUP
    T = -(-C // g)
    pad = T * g - C
    Yp = F.pad(Y, [0, 0] * (Y.dim() - 2) + [0, pad]) if pad else Y
    Yg = Yp.view(N, T, g, *Y.shape[2:])
    l = (H.B(Yg.abs().amax(2, keepdim=True)) - hedef).clamp(min=0)
    yuv = H.sru_yuvarla if H.YUVARLAMA_AE == "alg1" or hedef != 7 else H.round_shift
    c8 = yuv(Yg, l)
    return (c8 > 0).view(N, T * g, *Y.shape[2:])[:, :C].contiguous()


def _ileri_lms(katmanlar, A0, s_a0):
    """H._goruntu_ileri + her katman çıkışı için LMS pozitif maskesi (M[i+1] = katman i'nin çıkışı)."""
    assert all(k.tur == "conv" for k in katmanlar)
    s0 = s_a0 if torch.is_tensor(s_a0) else torch.full((A0.shape[0],), s_a0, device=A0.device, dtype=torch.long)
    A, s_a, Gs, M = [A0], [s0], [], [None]
    for k in katmanlar:
        Y = H.conv_fp(A[-1], k.W, k.s, k.p)
        Y8, Gn = H.sru_goruntu(Y, 7)
        if k.relu:
            Y8 = Y8.clamp(min=0)
        M.append(lms_pozitif(Y, 7) if MASKE == "lms" else None)
        A.append(Y8); s_a.append(s_a[-1] + k.sw + Gn); Gs.append(Gn)
    return A, s_a, Gs, M


def _adim_lms(katmanlar, A0, s_a0, y, m_u):
    """H._goruntu_adim'ın kopyası; tek fark ReLU-geri maskesi (MASKE)."""
    A, s_a, G_ileri, M = _ileri_lms(katmanlar, A0, s_a0)
    L = len(katmanlar)
    N = A0.shape[0]
    E = {L: H.clu_goruntu(A[-1].reshape(N, -1), s_a[-1], y).view(A[-1].shape)}
    s_e = {L: torch.zeros(N, device=A0.device, dtype=torch.long)}
    G_geri = {}
    for li in reversed(range(L)):
        k = katmanlar[li]
        El, X = E[li + 1], A[li]
        if li > 0:
            dX8, Gn = H.sru_goruntu(H.conv_bp(El, k.W, k.s, k.p, X.shape[2], X.shape[3]), 7)
            G_geri[("BP", li + 1)] = Gn
            if H._relu_once(katmanlar, li - 1):
                maske = M[li] if MASKE == "lms" else (X > 0)
                dX8 = torch.where(maske, dX8, torch.zeros_like(dX8))
            E[li] = dX8
            s_e[li] = s_e[li + 1] + k.sw + Gn
        t = s_a[li] + s_e[li + 1]
        canli = El.reshape(N, -1).ne(0).any(1)
        Gw = None
        if bool(canli.any()):
            tmin = int(t[canli].min().item())
            for tv in torch.unique(t[canli]).tolist():
                idx = ((t == tv) & canli).nonzero().flatten()
                parca = H.conv_wg(X[idx], El[idx], k.s, k.p)
                assert tv - tmin + int(H.B(parca.abs().max().view(1)).item()) + 8 < 63, "WG hizalaması int64'ü taşırır"
                parca = parca << (tv - tmin)
                Gw = parca if Gw is None else Gw + parca
        else:
            Gw = torch.zeros_like(k.W, dtype=torch.long)
        g8, G = H.sru_wg(Gw, m_u)
        G_geri[("WG", li + 1)] = G
        if H._GW_KAYIT is not None:
            H._GW_KAYIT.append((li, Gw.clone()))
        H._guncelle(k, Gw, g8, m_u)
    return dict(A=A, E=E, s_a=s_a, s_e=s_e, G_ileri=G_ileri, G_geri=G_geri)


def _esit(a, b):
    if torch.is_tensor(a):
        return torch.is_tensor(b) and a.shape == b.shape and torch.equal(a, b)
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_esit(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(_esit(x, z) for x, z in zip(a, b))
    return a == b


def _agirlik(K):
    return [(k.W.clone(), None if getattr(k, "Wk", None) is None else k.Wk.clone()) for k in K]


def test():
    global MASKE
    import egit as E
    H.GRUP, H.DOYMA, H.YUVARLAMA_AE, H.ALT_YARI = 16, False, "round", "shao"
    H.GUNCELLEME, H.KESIR, H.GORUNTU_G = "kesir", 4, True
    torch.backends.cudnn.allow_tf32 = False; torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.deterministic = True; torch.backends.cudnn.benchmark = False
    torch.manual_seed(7)
    yk, _ = E.veri(256, 0, 500); it = iter(yk)
    batchler = [tuple(t.to(H.DEV) for t in next(it)) for _ in range(2)]
    tamam, farklar = True, []
    for ad, yol in [("başlangıç (tohum 1)", None), ("t200 son", "results/t200_sifirdan_mu5_k4/durum.pt")]:
        K0 = E.int_ag_kur("vgg16like", 1)
        if yol:
            d = torch.load(yol, map_location="cpu", weights_only=False)
            for k, (W, sw) in zip(K0, d["agirlik"]):
                k.W, k.sw = W.to(H.DEV), sw
        for bi, (x, y) in enumerate(batchler):
            A0, s0 = E.float_to_int8(x)
            with torch.no_grad():
                Kr = copy.deepcopy(K0); r = _ORIJINAL_ADIM(Kr, A0, s0, y, 5)
                Kr2 = copy.deepcopy(K0); r2 = _ORIJINAL_ADIM(Kr2, A0, s0, y, 5)
                belirli = _esit(r, r2) and _esit(_agirlik(Kr), _agirlik(Kr2))
                MASKE = "gms"; Kg = copy.deepcopy(K0); rg = _adim_lms(Kg, A0, s0, y, 5)
                esit = _esit(r, rg) and _esit(_agirlik(Kr), _agirlik(Kg))
                MASKE = "lms"; Kl = copy.deepcopy(K0); rl = _adim_lms(Kl, A0, s0, y, 5)
                ileri = _esit(r["A"], rl["A"]) and _esit(r["s_a"], rl["s_a"])
                # maske farkı: LMS'te pozitif olup GMS'li aktivasyonda 0 olanların oranı (katman 1–13 çıkışları)
                _, _, _, M = _ileri_lms(K0, A0, s0)
                oran = []
                for i in range(1, len(K0)):
                    if K0[i - 1].relu:
                        poz = M[i]
                        oran.append(((r["A"][i] <= 0) & poz).sum().item() / max(poz.sum().item(), 1))
                ort = sum(oran) / len(oran)
                wcos = [F.cosine_similarity((a[1] - (k.W.long() << H.KESIR)).double().flatten(),
                                            (b[1] - (k.W.long() << H.KESIR)).double().flatten(), 0).item()
                        for a, b, k in zip(_agirlik(Kr), _agirlik(Kl), K0)]
            farklar.append((ad, ort))
            tamam &= belirli and esit and ileri
            print(f"{ad} batch {bi}: orijinal kendiyle belirli {belirli} | MASKE=gms ↔ H._goruntu_adim bit bit {esit} | "
                  f"MASKE=lms ileri aynı {ileri} | kesilen pozitif (LMS>0, GMS=0) ort %{100 * ort:.2f} "
                  f"(kat 1 %{100 * oran[0]:.1f}, max %{100 * max(oran):.1f}) | ΔW cos(lms, gms) min {min(wcos):.4f}",
                  flush=True)
    print("SAGLAMA", "PASS" if tamam else "FAIL")
    son = [o for a, o in farklar if a == "t200 son"]
    print(f"KAPI: t200 son ağırlıklarda ortalama kesilen pozitif %{100 * sum(son) / len(son):.2f}")


if __name__ == "__main__":
    if sys.argv[1] == "test":
        test()
    elif sys.argv[1] == "calistir":
        MASKE = "lms"
        H._goruntu_adim = _adim_lms
        import egit
        sys.argv = ["egit.py"] + sys.argv[2:]
        for b in ["--goruntu_G", "--guncelleme", "--kesir", "--mu"]:
            assert b in sys.argv, b
        assert sys.argv[sys.argv.index("--mod") + 1] == "int"
        print("tam_maske: H._goruntu_adim =", H._goruntu_adim.__name__, "MASKE =", MASKE, flush=True)
        egit.main()
