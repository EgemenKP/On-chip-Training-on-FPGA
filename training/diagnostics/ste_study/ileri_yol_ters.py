"""Ters yön (27.11): float eğitilmiş vgg16like_float200 ağırlıkları int8'e (katman başına 2'nin kuvveti ölçek) yuvarlanıp
eğitimdeki int ileri yoldan (H.ileri, GORUNTU_G) geçirilir. ~83,9 kalırsa int8 ileri yol iyi bir ağı taşıyabiliyor demektir."""
import sys, math, torch
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); import hizli_model as H, egit as E
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # ste_study/ (ileri_yol_olc)
from ileri_yol_olc import float_ileri

if __name__ == "__main__":
    H.GRUP, H.DOYMA, H.YUVARLAMA_AE, H.ALT_YARI = 16, False, "round", "shao"
    H.GUNCELLEME, H.KESIR, H.GORUNTU_G = "kesir", 4, True
    torch.backends.cudnn.allow_tf32 = False; torch.backends.cuda.matmul.allow_tf32 = False
    _, test_y = E.veri(256, 0, 500)
    d = torch.load("results/vgg16like_float200/durum.pt", map_location="cpu", weights_only=False)
    Wf = [v.to(H.DEV).double() for k, v in d["model"].items() if k.endswith(".weight")]
    K = E.int_ag_kur("vgg16like", 1)
    assert len(K) == len(Wf) and all(k.W.shape == w.shape for k, w in zip(K, Wf))
    W8 = []
    for k, w in zip(K, Wf):
        e = math.ceil(math.log2(w.abs().max().item()))
        k.W = torch.round(w * 2.0 ** (7 - e)).clamp(-128, 127).long(); k.sw = e - 7
        W8.append(k.W.double())
    with torch.no_grad():
        def olc(Wl, bit=None, int_giris=True):
            dogru = n = 0
            for x, y in test_y:
                x = x.to(H.DEV)
                X = E.float_to_int8(x)[0].double() if int_giris else x.double()
                dogru += (float_ileri(K, X, Wl, bit).reshape(len(y), -1).argmax(1).cpu() == y).sum().item(); n += len(y)
            return 100.0 * dogru / n
        print(f"F  float ağ, float ileri yol (referans)   : {olc(Wf, None, False):.2f}  (egri.csv: 83.91)", flush=True)
        print(f"G  float ağ, W int8, float aktivasyon     : {olc(W8):.2f}", flush=True)
        print(f"H  float ağ, tam int8 ileri yol (H.ileri) : {E.int_test(K, test_y):.2f}", flush=True)
