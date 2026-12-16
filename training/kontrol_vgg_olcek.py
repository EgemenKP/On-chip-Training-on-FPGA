# =============================================================================
#  kontrol_vgg_olcek.py — hizli_model ile dizi golden'ı VGG16-like'ın gerçek kanal genişliklerinde bit bit aynı mı?
#  kontrol_hizli.py yalnızca küçük ağlarda (≤ 33 kanal) karşılaştırıyor; burada 64…512 kanal, 14 katman
#  (vgg16like'ın aynı s1/s2 dizilişi), uzamsal boyut 8×8'den başlar (golden saf Python, süre için). 23.11 gece.
#  Kullanım: python kontrol_vgg_olcek.py [--katman N]   (N: ilk N katman + son katman; varsayılan hepsi)
# =============================================================================
import argparse
import time

from kontrol_hizli import karsilastir, DG, H

# D109 (16.12): dizi golden'ı Final Model aritmetiğinde; hizli_model aynı ayarlara çekilir (egit.py: --g_lms 7 --ae round
# --alt niti). --eski: D109 öncesi aritmetik (golden ve hizli_model'in eski varsayılanları).

KANAL = [(3, 64, 1), (64, 64, 1), (64, 128, 2), (128, 128, 1), (128, 256, 2), (256, 256, 1), (256, 256, 1),
         (256, 512, 2), (512, 512, 1), (512, 512, 1), (512, 512, 2), (512, 512, 1), (512, 512, 1)]


def ag(n, h0=8, batch=2):
    k, h = [], h0
    for cin, cout, s in KANAL[:n]:
        k.append(dict(cin=cin, cout=cout, h=h, w=h, s=s, p=1, relu=1, sw=-8))
        h = (h + 2 - 3) // s + 1
    k.append(dict(cin=k[-1]["cout"], cout=10, h=h, w=h, s=2, p=1, relu=0, sw=-9))   # D101 sonu
    return dict(ad=f"vgg_olcek{n}", batch=batch, tohum=23, katmanlar=k)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--katman", type=int, default=len(KANAL))
    ap.add_argument("--h0", type=int, default=8, help="giriş boyu; son katmana 1x1 ya da 2x2 ulaşmalı")
    ap.add_argument("--eski", action="store_true", help="D109 öncesi aritmetiği sına")
    a = ap.parse_args()
    if a.eski:
        DG.FE.D109, DG.SRU.ALT_YARI = False, "shao"
    else:
        H.G_LMS, H.YUVARLAMA_AE, H.ALT_YARI = 7, "round", "niti"
    t0 = time.time()
    g = ag(a.katman, a.h0)
    h = karsilastir(g)
    kanal = [k["cout"] for k in g["katmanlar"]]
    print(f"[{g['ad']}] kanallar {kanal}, batch {g['batch']}: " + ("BIT BIT AYNI" if not h else "FARK: " + ", ".join(h)))
    print(f"SONUC kontrol_vgg_olcek: {'PASS' if not h else 'FAIL'} ({time.time() - t0:.0f} s)")
