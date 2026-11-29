"""İleri yol ölçümü (27.11): t200_sifirdan_mu5_k4 son ağırlıklarıyla test doğruluğu, ileri yolun hassasiyetine göre.
Ağ bias'sız, BN'siz, tamamen konvolüsyonel (ReLU + son katman doğrusal) → pozitif ölçekten bağımsız; katman başına
görüntü başına normalleştirmek argmax'ı değiştirmez. Aritmetiğe/eğitim koduna dokunmaz, yalnızca okur."""
import sys, torch, torch.nn.functional as F
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); import hizli_model as H, egit as E

def float_ileri(K, X, Wler, bit=None):
    """bit=None: float aktivasyon. bit=k: görüntü başına 2'nin kuvveti ölçekli k bitlik işaretli yuvarlama (int yolun
    G = B(M) - 7 kuralının float taklidi; 16'lık grup çift yuvarlaması YOK)."""
    for k, W in zip(K, Wler):
        Y = F.conv2d(X, W, stride=k.s, padding=k.p)
        M = Y.abs().amax((1, 2, 3), keepdim=True).clamp(min=1e-30)
        e = torch.floor(torch.log2(M)) + 1                    # B(M): M'nin bit uzunluğu karşılığı
        if bit is not None:
            adim = 2.0 ** (e - (bit - 1))
            Y = torch.round(Y / adim) * adim
        Y = Y / 2.0 ** e                                        # taşmayı önle (ölçekten bağımsız)
        X = Y.clamp(min=0) if k.relu else Y
    return X

if __name__ == "__main__":
    H.GRUP, H.DOYMA, H.YUVARLAMA_AE, H.ALT_YARI = 16, False, "round", "shao"
    H.GUNCELLEME, H.KESIR, H.GORUNTU_G = "kesir", 4, True
    torch.backends.cudnn.allow_tf32 = False; torch.backends.cuda.matmul.allow_tf32 = False
    _, test_y = E.veri(256, 0, 500)
    d = torch.load("results/t200_sifirdan_mu5_k4/durum.pt", map_location="cpu", weights_only=False)
    print("checkpoint epoch:", d["epoch"], "kesir:", d.get("kesir"))
    K = E.int_ag_kur("vgg16like", 1)
    for k, (W, sw) in zip(K, d["agirlik"]):
        k.W, k.sw = W.to(H.DEV), sw
    W8 = [k.W.double() for k in K]
    Wk = [w.to(H.DEV).double() / 2 ** H.KESIR for w in d["Wk"]]
    print("Wk/16 ile W farkı (max |.|):", max((a - b).abs().max().item() for a, b in zip(Wk, W8)))

    print(f"A  int yol (H.ileri, eğitimdeki)       : {E.int_test(K, test_y):.2f}  (egri.csv son: 73.88)", flush=True)
    kollar = [("B  float akt., W int8, giriş int8 ", W8, None, True),
              ("C  float akt., Wk/16, giriş int8   ", Wk, None, True),
              ("D  float akt., W int8, giriş float ", W8, None, False),
              ("E8 8 bit akt. taklidi, W int8      ", W8, 8, True),
              ("E10 10 bit akt.                    ", W8, 10, True),
              ("E12 12 bit akt.                    ", W8, 12, True)]
    with torch.no_grad():
        for ad, Wl, bit, int_giris in kollar:
            dogru = n = 0
            for x, y in test_y:
                x = x.to(H.DEV)
                if int_giris:
                    A0, _ = E.float_to_int8(x); X = A0.double()
                else:
                    X = x.double()
                out = float_ileri(K, X, Wl, bit)
                dogru += (out.reshape(len(y), -1).argmax(1).cpu() == y).sum().item(); n += len(y)
            print(f"{ad}: {100.0 * dogru / n:.2f}", flush=True)
