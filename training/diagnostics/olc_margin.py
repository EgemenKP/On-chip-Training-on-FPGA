"""Margin ölçümü (04.12; eğitim yok, repo aritmetiği DEĞİŞMEZ; Ego: "koşu bitince margin ölçümünü de yap").
Soru: int8'in float'a kalan açığı genelleme açığı (olc_genelleme_egrisi.py: eğitim doğruluğu ~68'den sonra ayrılıyor).
Hipotez (Claude, 04.12): ölü görüntü (CLU hatası tümden 0) gradyan vermez → int8 doğru bildiği görüntünün margin'ini
büyütmeyi bırakır; float CE ise küçük ama sıfır olmayan gradyanla büyütmeye devam eder.
Koşudan ÖNCE yazılan beklenti (hipotez doğruysa):
  B1. int8'de eğitim setindeki ölü görüntülerin margin'i dar bir bantta, ölüm eşiğinin hemen üstünde toplanır
      (ölü görüntülerin margin p10 ile p50'si birbirine yakın), float'ta doğru bilinen görüntülerin margin'i geniş yayılır.
  B2. Doğru bilinen eğitim görüntülerinde int8'in margin medyanı float'tan belirgin küçüktür.
  B3. Test setinde int8'in doğru bildiği görüntülerin küçük-margin payı float'tan büyüktür.
  Hipotez yanlışsa: ölü görüntülerin margin'i geniş yayılır (eşikte yığılma yok) ve medyanlar yakın çıkar.
Ölçüler (her checkpoint; eğitim seti augmentation'SIZ 50k, test 10k):
  doğruluk, softmax-CE (ağın kendi logit'iyle), margin = z_doğru − max_{j≠doğru} z_j (doğal log birimi; int8 logit'i
  A[L]·2^s_a[L], CLU'nun gördüğü değer), p_doğru, int8 için ölü oranı (clu_goruntu çıkışı tümden 0).
Sınırlar: float ep200 eğitim 99,7, int8 ep200 ~97,5: eşit eğitim doğruluğunda değil. Erken çift (ep30) de eşit değil
(float 77,5, int8 68,3). Margin'ler ağlar arası doğrudan kıyaslanabilir: ikisi de softmax'ın gördüğü logit.
Kullanım (training/ içinden): python diagnostics/olc_margin.py [goruntu_sayisi_sinir]
Çıktı: stdout (kuyrukta results/margin.txt)"""
import os, sys, torch, torch.nn.functional as F, torchvision, torchvision.transforms as TR
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import hizli_model as H, egit as E

NOKTALAR = [  # (ad, klasör)
    ("float ep200", "results/vgg16like_float200"),
    ("int8 t200 ep200 (Alg. 1 g8)", "results/t200_sifirdan_mu5_k4"),
    ("int8 sr_kesir ep200 (SR g8)", "results/sr_kesir200"),
    ("float ep30 tohum 2", "results/xavier_float30_tohum2"),
    ("int8 ep30 tohum 2 (Alg. 1 g8)", "results/f2_t200_tohum2"),
]
Q = (0.10, 0.25, 0.50, 0.75, 0.90)


def yukle(yol):
    d = torch.load(os.path.join(yol, "durum.pt"), map_location="cpu", weights_only=False)
    if "model" in d:
        m = E.FloatAg("vgg16like").to(H.DEV); m.load_state_dict(d["model"]); m.eval()
        return "float", m
    K = E.int_ag_kur("vgg16like", 1)
    for k, (W, sw) in zip(K, d["agirlik"]):
        k.W, k.sw = W.to(H.DEV), sw
    return "int", K


def logitler(tur, ag, x, y):
    """Dönüş: logit (N, 10) float64, ölü (N,) bool (float için None)."""
    if tur == "float":
        return ag(x).double(), None
    A0, s0 = E.float_to_int8(x)
    A, s_a, _, _ = H.ileri(ag, A0, s0)
    a = A[-1].reshape(len(y), -1)
    z = a.double() * torch.pow(2.0, s_a[-1].double()).view(-1, 1)
    olu = ~H.clu_goruntu(a, s_a[-1], y).ne(0).any(1)
    return z, olu


def olc(tur, ag, yukleyici, sinir):
    Z, Y, O = [], [], []
    n = 0
    with torch.no_grad():
        for x, y in yukleyici:
            x, y = x.to(H.DEV), y.to(H.DEV)
            z, o = logitler(tur, ag, x, y)
            Z.append(z.cpu()); Y.append(y.cpu()); O.append(o.cpu() if o is not None else None)
            n += len(y)
            if sinir and n >= sinir:
                break
    Z, Y = torch.cat(Z), torch.cat(Y)
    O = torch.cat(O) if O[0] is not None else None
    zd = Z.gather(1, Y.view(-1, 1)).squeeze(1)
    diger = Z.scatter(1, Y.view(-1, 1), float("-inf")).max(1).values
    return dict(margin=zd - diger, dogru=Z.argmax(1) == Y, ce=F.cross_entropy(Z, Y, reduction="none"),
                p=torch.softmax(Z, 1).gather(1, Y.view(-1, 1)).squeeze(1), olu=O)


def ql(t):
    return " ".join(f"{v:7.2f}" for v in torch.quantile(t.double(), torch.tensor(Q, dtype=torch.float64)).tolist()) \
        if len(t) else "      –" * len(Q)


def rapor(ad, kume, r):
    m, d = r["margin"], r["dogru"]
    print(f"  {kume:6s} n={len(m):5d} | doğruluk {100 * d.double().mean():6.2f} | CE {r['ce'].mean():7.4f} | "
          f"p_doğru medyan {r['p'].median():.4f}")
    print(f"         margin, tümü        (p10 p25 p50 p75 p90): {ql(m)}")
    print(f"         margin, doğru olanlar                    : {ql(m[d])}")
    print(f"         doğru olanlarda margin < 2 / < 5 payı     : %{100 * (m[d] < 2).double().mean():5.1f} / "
          f"%{100 * (m[d] < 5).double().mean():5.1f}")
    if r["olu"] is not None:
        o = r["olu"]
        print(f"         ölü oranı %{100 * o.double().mean():5.1f} | ölülerin margin'i: {ql(m[o])}")
        print(f"         canlı-doğru olanların margin'i              : {ql(m[d & ~o])}")


if __name__ == "__main__":
    H.GRUP, H.DOYMA, H.YUVARLAMA_AE, H.ALT_YARI = 16, False, "round", "shao"
    H.GUNCELLEME, H.KESIR, H.GORUNTU_G = "kesir", 4, True       # ileri geçiş, t200 / sr_kesir koşularıyla aynı
    torch.backends.cudnn.allow_tf32 = False; torch.backends.cuda.matmul.allow_tf32 = False
    sinir = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    tr = TR.Compose([TR.ToTensor(), TR.Normalize(E.ORT, E.STD)])  # eğitim seti de augmentation'sız
    kumeler = [("eğitim", torchvision.datasets.CIFAR10(E.VERI, train=True, download=False, transform=tr)),
               ("test", torchvision.datasets.CIFAR10(E.VERI, train=False, download=False, transform=tr))]
    print(f"Margin ölçümü; cihaz {H.DEV}; görüntü sınırı {sinir or 'yok'}; margin doğal log birimi "
          f"(margin 5 ≈ p_doğru en az %99,3, iki sınıf arasında)", flush=True)
    for ad, yol in NOKTALAR:
        if not os.path.exists(os.path.join(yol, "durum.pt")):
            print(f"\n== {ad}: {yol}/durum.pt yok, atlandı"); continue
        tur, ag = yukle(yol)
        print(f"\n== {ad} ({tur}; {yol})", flush=True)
        for kume, ds in kumeler:
            yk = torch.utils.data.DataLoader(ds, 250, shuffle=False, num_workers=0)
            rapor(ad, kume, olc(tur, ag, yk, sinir))
            sys.stdout.flush()
