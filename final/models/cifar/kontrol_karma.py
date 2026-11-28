# =============================================================================
#  kontrol_karma.py — karma modun (karma.py) doğruluk testleri (öğrenme etabı, Görev 1)
#  Kullanım: python kontrol_karma.py   → her test PASS/FAIL, sonda özet
# =============================================================================
import sys

import torch
import torch.nn.functional as F

import hizli_model as H
from egit import ag_tanimi, float_to_int8
from karma import KarmaAg, KarmaKatman, hata_nicemle

DEV = H.DEV
SONUC = []


def rapor(ad, ok, ek=""):
    SONUC.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {ad} {ek}", flush=True)


def int_esi(m):
    """KarmaAg'ın o anki nicemlenmiş ağırlıklarıyla hizli_model katman listesi."""
    K, cin = [], 3
    for Wf, (s, p, relu) in zip(m.W, m.ayar):
        W8, sw = float_to_int8(Wf.detach())
        k = H.Katman("conv", cin, Wf.shape[0], s, p, relu, sw)
        k.W = W8
        K.append(k)
        cin = Wf.shape[0]
    return K


def test_ileri_bit_bit(n):
    torch.manual_seed(5)
    m = KarmaAg("vgg16like", bp_int=False).to(DEV)
    x = torch.randn(n, 3, 32, 32, device=DEV)
    ara = []
    with torch.no_grad():
        m(x, ara=ara)
        A0, s0 = float_to_int8(x)
        A, s_a, _, _ = H.ileri(int_esi(m), A0, s0)
    ok = all(torch.equal(torch.round(o.double() * 2.0 ** (-s)).long(), A[i + 1]) and s == s_a[i + 1]
             for i, (o, s) in enumerate(ara))
    rapor(f"test_ileri_bit_bit (n={n})", ok)


def test_ste_float_esit():
    torch.manual_seed(6)
    m = KarmaAg("vgg16like", bp_int=False).to(DEV)
    x = torch.randn(16, 3, 32, 32, device=DEV)
    y = torch.randint(0, 10, (16,), device=DEV)
    ara = []
    F.cross_entropy(m(x, ara=ara), y).backward()
    dW_karma = [W.grad.clone() for W in m.W]
    # Elle kurulan float32 grafik: ileri değerler karma'nınkiler (STE), geri geçiş autograd
    A0, s0 = float_to_int8(x)
    h = A0.float() * 2.0 ** s0
    Wl = [W.detach().clone().requires_grad_(True) for W in m.W]
    for Wf, (s, p, relu), (o, _) in zip(Wl, m.ayar, ara):
        W8, sw = float_to_int8(Wf.detach())
        Wd = Wf + (W8.float() * 2.0 ** sw - Wf).detach()
        yv = F.conv2d(h, Wd, stride=s, padding=p)
        h = yv + (o - yv).detach()
        if relu:
            h = h * (o > 0).float()
    F.cross_entropy(h.flatten(1), y).backward()
    hata = max(((a - W.grad).abs().max() / W.grad.abs().max().clamp(min=1e-30)).item() for a, W in zip(dW_karma, Wl))
    rapor("test_ste_float_esit", hata < 1e-3, f"(en büyük göreli fark {hata:.2e})")


def test_hata_nicemle():
    torch.manual_seed(7)
    ok = True
    for alt in ("shao", "niti"):
        H.ALT_YARI = alt
        g = torch.randint(-127, 128, (4, 40, 5, 5), device=DEV).float() * 2.0 ** -9
        ok &= torch.equal(hata_nicemle(g), g)                     # zaten 8 bit: değişmez
        r = torch.randn(4, 40, 5, 5, device=DEV)
        q = hata_nicemle(r * 1e-12) / 1e-12
        # Grup maksimumu yukarı yuvarlanınca 128 → −128 sarması (D59, DOYMA=False) donanımda da var; o yüzden
        # en büyük fark değil, elemanların %99,9'u toleransta istenir.
        yakin = ((q - r).abs() < r.abs().max() / 32).float().mean().item()
        ok &= bool(torch.isfinite(q).all()) and yakin > 0.999
    H.ALT_YARI = "shao"
    ok &= torch.equal(hata_nicemle(torch.zeros(3, 10, device=DEV)), torch.zeros(3, 10, device=DEV))
    rapor("test_hata_nicemle", ok)


def test_s2_boyut():
    ok = True
    for hw in (32, 2):
        x = (torch.randint(0, 128, (2, 16, hw, hw), device=DEV).float() * 2.0 ** -7).requires_grad_(True)
        Wf = torch.randn(8, 16, 3, 3, device=DEV, requires_grad=True)
        out = KarmaKatman.apply(x, -7, Wf, 2, 1, True, True, False, [])
        out.sum().backward()
        ok &= x.grad is not None and x.grad.shape == x.shape and Wf.grad.shape == Wf.shape
    rapor("test_s2_boyut", ok)


def test_gms_yok():
    """Ortak G'siz yol: tek grupta (GRUP=0) standart yolla bit bit aynı; 16'lık grupta her grubun en büyüğü 7 bit."""
    torch.manual_seed(8)
    x = torch.randn(4, 3, 32, 32, device=DEV)
    ok = True
    H.GRUP = 0
    m0 = KarmaAg("vgg16like", bp_int=False).to(DEV)
    m = KarmaAg("vgg16like", bp_int=False, gms=False).to(DEV)
    m.load_state_dict(m0.state_dict())
    with torch.no_grad():
        a, b = [], []
        m0(x, ara=a); m(x, ara=b)
    ok &= all(torch.equal(o1, o2) for (o1, _), (o2, _) in zip(a, b))
    H.GRUP = 16
    with torch.no_grad():
        b = []; m(x, ara=b)
        o = b[3][0]                                          # 4. katman çıkışı (N, 128, 16, 16)
        g = o.view(4, 8, 16, 16, 16).abs().amax(2)            # grup maksimumu
        ust = torch.floor(torch.log2(g.clamp(min=1e-30)))
        mant = g / 2.0 ** (ust - 6)                           # en büyük eleman 7 bit mantisa sahip olmalı
        ok &= bool(((g == 0) | ((mant >= 64) & (mant <= 128))).all())
    rapor("test_gms_yok", ok)


def test_hata_nicemle_gms_yok():
    """Hata nicemleme ortak G'siz: tek grupta ortak G'li ile aynı; 16'lık grupta küçük grup da 7 bit tutar."""
    torch.manual_seed(9)
    r = torch.randn(4, 32, 6, 6, device=DEV)
    r[:, 16:] *= 1e-4                                         # ikinci grup çok küçük
    H.GRUP = 0
    ok = torch.equal(hata_nicemle(r, gms=False), hata_nicemle(r))
    H.GRUP = 16
    q, q0 = hata_nicemle(r, gms=False), hata_nicemle(r)
    kucuk = r[:, 16:].abs().max()
    # Grup maksimumu 128 → −128 sarması (D59) tek tük elemanı bozar; bu yüzden eleman oranıyla bakılır.
    yakin = lambda t: ((t[:, 16:] - r[:, 16:]).abs() < kucuk / 64).float().mean().item()
    ok &= yakin(q) > 0.99                                     # küçük grup korunuyor
    ok &= yakin(q0) < 0.5                                     # ortak G'de kayboluyor (karşı örnek)
    rapor("test_hata_nicemle_gms_yok", bool(ok))


def test_bp_int_bagimsiz():
    """T2 (bp_int) geri geçişi, standart autograd + kancalarla kurulan ikinci bir uygulamayla aynı mı (aday 5)."""
    torch.manual_seed(10)
    m = KarmaAg("vgg16like", bp_int=True).to(DEV)
    x = torch.randn(16, 3, 32, 32, device=DEV)
    y = torch.randint(0, 10, (16,), device=DEV)
    ara = []
    F.cross_entropy(m(x, ara=ara), y).backward()
    dW_karma = [W.grad.clone() for W in m.W]
    A0, s0 = float_to_int8(x)
    h = A0.float() * 2.0 ** s0
    Wl = [W.detach().clone().requires_grad_(True) for W in m.W]
    for i, (Wf, (s, p, relu), (o, _)) in enumerate(zip(Wl, m.ayar, ara)):
        W8, sw = float_to_int8(Wf.detach())
        Wd = Wf + (W8.float() * 2.0 ** sw - Wf).detach()
        yv = F.conv2d(h, Wd, stride=s, padding=p)
        h = yv + (o - yv).detach()
        if relu:
            h = h * (o > 0).float()
        if i < len(Wl) - 1:
            h.register_hook(hata_nicemle)                     # bir sonraki katmanın dx'i nicemlenir
    lg = h.flatten(1)
    lg.register_hook(hata_nicemle)                            # logits (CLU'nun yeri)
    F.cross_entropy(lg, y).backward()
    hata = max(((a - W.grad).abs().max() / W.grad.abs().max().clamp(min=1e-30)).item() for a, W in zip(dW_karma, Wl))
    rapor("test_bp_int_bagimsiz", hata < 1e-3, f"(en büyük göreli fark {hata:.2e})")


def test_goruntu_G():
    """Görüntü başına G: batch'teki her görüntü, tek başına standart yoldan geçmiş hâliyle bit bit aynı."""
    torch.manual_seed(11)
    m0 = KarmaAg("vgg16like", bp_int=False).to(DEV)
    m = KarmaAg("vgg16like", bp_int=False, goruntu=True).to(DEV)
    m.load_state_dict(m0.state_dict())
    x = torch.randn(4, 3, 32, 32, device=DEV)
    A0, s0 = float_to_int8(x)                                 # aynı giriş ölçeği (batch başına) her ikisinde de
    x = A0.float() * 2.0 ** s0
    ok = True
    with torch.no_grad():
        hep = m(x)
        for n in range(4):
            tek = m0(x[n:n + 1])
            ok &= torch.equal(hep[n:n + 1], tek)
    rapor("test_goruntu_G", bool(ok))


def test_hata_nicemle_goruntu():
    """BP hatası, görüntü başına G: her görüntü tek başına standart hata_nicemle'den geçmiş hâliyle bit bit aynı."""
    torch.manual_seed(13)
    ok = True
    for sekil in ((5, 40, 6, 6), (5, 10)):
        g = torch.randn(*sekil, device=DEV) * 1e-6
        g[1] *= 1e-3                                          # görüntü üsleri belirgin farklı
        g[3] = 0                                              # sıfır görüntü sıfır kalmalı
        q = hata_nicemle(g, goruntu=True)
        ok &= all(torch.equal(q[n:n + 1], hata_nicemle(g[n:n + 1])) for n in range(g.shape[0]))
        ok &= not torch.equal(q, hata_nicemle(g))             # batch ortak G'den farklı olmalı
    rapor("test_hata_nicemle_goruntu", bool(ok))


if __name__ == "__main__":
    assert [t[0] for t in ag_tanimi("vgg16like")] == ["conv"] * 14
    test_ileri_bit_bit(8)
    test_ileri_bit_bit(500)
    test_ste_float_esit()
    test_hata_nicemle()
    test_s2_boyut()
    test_gms_yok()
    test_hata_nicemle_gms_yok()
    test_bp_int_bagimsiz()
    test_goruntu_G()
    test_hata_nicemle_goruntu()
    print(f"OZET: {sum(SONUC)}/{len(SONUC)} PASS")
    sys.exit(0 if all(SONUC) else 1)
