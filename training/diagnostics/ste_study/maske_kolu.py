"""Maske kolu K3 (28.11, yalnızca teşhis; repo dosyaları DEĞİŞMEZ).
K0 (karma T1, görüntü başına G, ae round) ile tek fark: ReLU-geri maskesi GMS'ten geçmiş çıkıştan (out > 0, D86) değil,
ham LMS çıkışından (c8 > 0; D78'e göre tamponda saklanan değer) alınır. İleri geçiş birebir aynı.
  python maske_kolu.py test                 → bit-exact sağlama (MASKE=gms ↔ karma.py) + maske farkı istatistiği
  python maske_kolu.py calistir <egit args> → karma.KarmaKatman yerine MaskeKatman (MASKE=lms) ile egit.main()
Çalışma dizini training/ olmalı (run çıktıları results/ altına)."""
import sys, os, copy, torch, torch.nn.functional as F
from torch.nn.grad import conv2d_input, conv2d_weight
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))  # training/
import hizli_model as H
import karma
from karma import KarmaKatman, KarmaAg, grup_olcekli, hata_nicemle
from egit import float_to_int8

MASKE = "lms"


class MaskeKatman(KarmaKatman):
    @staticmethod
    def forward(ctx, x, s_x, Wf, s, p, relu, bp_int, ilk, kayit, gms=True, goruntu=False):
        assert gms and goruntu, "maske kolu yalnızca görüntü başına G (K0 ayarı) için"
        W8, sw = float_to_int8(Wf.detach())
        olcek = torch.pow(2.0, -s_x.double()).view(-1, *[1] * (x.dim() - 1))
        A8 = torch.round(x.double() * olcek).long()
        c8, l = grup_olcekli(H.conv_fp(A8, W8, s, p))
        Gn = l.flatten(1).amax(1)
        Y8 = H.sru_yuvarla(c8, Gn.view(-1, 1, 1, 1) - l)
        if relu:
            Y8 = Y8.clamp(min=0)
        s_y = s_x + sw + Gn
        out = (Y8.double() * torch.pow(2.0, s_y.double()).view(-1, 1, 1, 1)).float()
        kayit.append(s_y)
        maske = (c8 > 0) if MASKE == "lms" else (out > 0)
        ctx.save_for_backward(x, W8, maske)
        ctx.ayar = (sw, s, p, relu, bp_int, ilk, gms, goruntu)
        return out

    @staticmethod
    def backward(ctx, g):
        x, W8, maske = ctx.saved_tensors
        sw, s, p, relu, bp_int, ilk, gms, goruntu = ctx.ayar
        if relu:
            g = g * maske.to(g.dtype)
        Wd = W8.to(g.dtype) * 2.0 ** sw
        dW = conv2d_weight(x, Wd.shape, g, stride=s, padding=p)
        dx = None
        if not ilk:
            dx = conv2d_input(x.shape, Wd, g, stride=s, padding=p)
            if bp_int:
                dx = hata_nicemle(dx, gms, goruntu)
        return dx, None, dW, None, None, None, None, None, None, None, None


def _adim(katman_sinifi, durum, x, y):
    karma.KarmaKatman = katman_sinifi
    try:
        torch.manual_seed(1)
        m = KarmaAg("vgg16like", False, gms=True, goruntu=True).to(H.DEV)
        if durum is not None:
            m.load_state_dict(durum)
        out = m(x)
        F.cross_entropy(out, y).backward()
        return out.detach(), [w.grad.detach().clone() for w in m.W]
    finally:
        karma.KarmaKatman = KarmaKatman


def test():
    global MASKE
    import egit as E
    H.GRUP, H.DOYMA, H.YUVARLAMA_AE, H.ALT_YARI = 16, False, "round", "shao"
    torch.backends.cudnn.allow_tf32 = False; torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.deterministic = True; torch.backends.cudnn.benchmark = False
    torch.manual_seed(7)
    yk, _ = E.veri(256, 0, 500); it = iter(yk)
    batchler = [tuple(t.to(H.DEV) for t in next(it)) for _ in range(2)]
    d = torch.load("results/f2_K0_karma_T1/durum.pt", map_location="cpu", weights_only=False)["model"]
    tamam = True
    for ad, durum in [("başlangıç", None), ("K0 30. ep", d)]:
        for bi, (x, y) in enumerate(batchler):
            o_ref, g_ref = _adim(KarmaKatman, durum, x, y)
            o_ref2, g_ref2 = _adim(KarmaKatman, durum, x, y)
            belirli = torch.equal(o_ref, o_ref2) and all(torch.equal(a, b) for a, b in zip(g_ref, g_ref2))
            MASKE = "gms"; o_g, g_g = _adim(MaskeKatman, durum, x, y)
            esit = torch.equal(o_ref, o_g) and all(torch.equal(a, b) for a, b in zip(g_ref, g_g))
            MASKE = "lms"; o_l, g_l = _adim(MaskeKatman, durum, x, y)
            ileri = torch.equal(o_ref, o_l)
            cosl = [torch.nn.functional.cosine_similarity(a.flatten(), b.flatten(), 0).item() for a, b in zip(g_ref, g_l)]
            tamam &= belirli and esit and ileri
            print(f"{ad} batch {bi}: referans kendiyle belirli {belirli} | MASKE=gms ↔ karma.py bit bit {esit} | "
                  f"MASKE=lms ileri aynı {ileri} | dW cos(lms, gms) min {min(cosl):.4f} ort {sum(cosl) / len(cosl):.4f}",
                  flush=True)
    print("SAGLAMA", "PASS" if tamam else "FAIL")


if __name__ == "__main__":
    if sys.argv[1] == "test":
        test()
    elif sys.argv[1] == "calistir":
        MASKE = "lms"
        karma.KarmaKatman = MaskeKatman
        import egit
        sys.argv = ["egit.py"] + sys.argv[2:]
        assert "--goruntu_G" in sys.argv and "--mod" in sys.argv and "--bp_int" not in sys.argv
        print("maske_kolu: karma.KarmaKatman =", karma.KarmaKatman.__name__, "MASKE =", MASKE, flush=True)
        egit.main()
