# =============================================================================
#  olc_olu_kanal_float.py — float ağda ölü ReLU kanalı ve aktivasyon seyrekliği (He init deneyi, 03.12)
#  Danışmanın hipotezi: Xavier'li ReLU ağında ölü nöron çok olur. int8 run'larında bunu Saglik ölçüyor
#  (saglik.csv); float run'larında ölçüm yok. Bu betik aynı tanımla ölçer: sabit 500 test görüntüsünde
#  (karıştırmasız test yükleyicisinin ilk batch'i) hiç > 0 olmayan çıkış kanalı = ölü. Ek olarak sıfır
#  aktivasyon oranı ve katman çıkışının std'si (sinyal sönümü). Eğitim yok, aritmetiğe dokunmaz. CPU'da çalışır.
#  Kullanım: python olc_olu_kanal_float.py --tohum 2 --init he [--durum ../results/he_float30_tohum2/durum.pt]
#            (--durum yoksa başlangıç ağırlıkları)
# =============================================================================
import argparse
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import torch
import torch.nn as nn

import egit as E


def olc(m, x):
    satir = []
    h = x
    with torch.no_grad():
        for kat in m.ag:
            h = kat(h)
            if isinstance(kat, nn.ReLU):
                olu = (h.amax((0, 2, 3)) == 0).float().mean().item() * 100
                sifir = (h == 0).float().mean().item() * 100
                satir.append((olu, sifir, h.std().item()))
    return satir, h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ag", default="vgg16like")
    ap.add_argument("--tohum", type=int, default=1)
    ap.add_argument("--init", default="xavier", choices=["xavier", "he"])
    ap.add_argument("--durum", default="")
    a = ap.parse_args()
    torch.manual_seed(a.tohum)
    m = E.FloatAg(a.ag, a.init)
    if a.durum:
        d = torch.load(a.durum, map_location="cpu", weights_only=False)
        assert d["mod"] == "float" and d.get("init", "xavier") == a.init, "durum.pt bu ayarın değil"
        m.load_state_dict(d["model"]); ep = d["epoch"]
    else:
        ep = 0
    m.eval()
    _, test_y = E.veri(256, 0, 500)
    x = next(iter(test_y))[0]
    satir, cikis = olc(m, x)
    print(f"{a.ag} init={a.init} tohum={a.tohum} epoch={ep}")
    print("ölü kanal %   : " + " ".join(f"{o:.1f}" for o, _, _ in satir) + f"  | en çok {max(o for o, _, _ in satir):.1f}")
    print("sıfır akt. %  : " + " ".join(f"{s:.0f}" for _, s, _ in satir))
    print("çıkış std     : " + " ".join(f"{v:.2g}" for _, _, v in satir) + f"  | logit std {cikis.std().item():.2g}")


if __name__ == "__main__":
    main()
