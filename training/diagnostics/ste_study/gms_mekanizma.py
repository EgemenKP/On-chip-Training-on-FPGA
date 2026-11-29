"""STE incelemesi (27.11), yalnızca ölçüm: karma ileri geçişte aktivasyon nicemlemesinin kaybettirdiği bilgi.
Üç ileri yol (karma.py, değiştirilmeden): T1 (batch ortak G), K0 (görüntü başına ortak G), gms_yok (grup başına ölçek).
Katman başına, o yolun kendi girişiyle: (i) tam conv'da pozitif olup nicemlenince 0 olan oran = STE'de ReLU maskesinin
kestiği gradyan; (ii) göreli L2 hata. Ağırlık: tohum 1 başlangıcı ve K0'ın 30. epochu."""
import sys, torch, torch.nn.functional as F
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); import hizli_model as H, egit as E
from karma import KarmaAg
from egit import float_to_int8

def olc(m, batch):
    L = len(m.W); r = torch.zeros(L, 2, dtype=torch.float64)
    for x, _ in batch:
        ara = []
        with torch.no_grad():
            m(x, ara)
            A8, s = float_to_int8(x)
            girisler = [A8.double() * 2.0 ** s] + [h.double() for h, _ in ara[:-1]]
            for i, (Wf, (st, p, relu)) in enumerate(zip(m.W, m.ayar)):
                W8, sw = float_to_int8(Wf)
                Y = F.conv2d(girisler[i], W8.double() * 2.0 ** sw, stride=st, padding=p)
                out = ara[i][0].double()
                ref = Y.clamp(min=0) if relu else Y
                poz = Y > 0
                r[i, 0] += ((out <= 0) & poz).sum().item() / max(poz.sum().item(), 1)
                r[i, 1] += ((out - ref).norm() / ref.norm().clamp(min=1e-300)).item()
    return r / len(batch)

if __name__ == "__main__":
    H.GRUP, H.DOYMA, H.YUVARLAMA_AE, H.ALT_YARI = 16, False, "round", "shao"
    torch.backends.cudnn.allow_tf32 = False; torch.backends.cuda.matmul.allow_tf32 = False
    torch.manual_seed(7)
    yk, _ = E.veri(256, 0, 500); it = iter(yk)
    batch = [tuple(t.to(H.DEV) for t in next(it)) for _ in range(2)]
    yollar = [("T1 batch-G", dict(gms=True, goruntu=False)), ("K0 goruntu-G", dict(gms=True, goruntu=True)),
              ("gms_yok", dict(gms=False, goruntu=False))]
    d = torch.load("results/f2_K0_karma_T1/durum.pt", map_location="cpu", weights_only=False)
    print("K0 checkpoint epoch:", d["epoch"])
    for nokta in ["başlangıç (tohum 1)", "K0 30. epoch"]:
        sonuc = {}
        for ad, kw in yollar:
            torch.manual_seed(1)
            m = KarmaAg("vgg16like", False, **kw).to(H.DEV)
            if nokta.startswith("K0"):
                m.load_state_dict(d["model"])
            sonuc[ad] = olc(m, batch)
        print(f"\n== {nokta}: kesilen pozitif oranı (STE maskesi) | göreli L2 hata")
        print("kat " + "".join(f"{ad:>22s}" for ad, _ in yollar))
        for i in range(len(sonuc["gms_yok"])):
            print(f"{i + 1:3d} " + "".join(f"{sonuc[ad][i, 0]:10.3f} | {sonuc[ad][i, 1]:8.3f}" for ad, _ in yollar))
        print("ORT " + "".join(f"{sonuc[ad][:13, 0].mean():10.3f} | {sonuc[ad][:, 1].mean():8.3f}" for ad, _ in yollar),
              "(kesilen ort. 1–13, son katman ReLU'suz)", flush=True)
