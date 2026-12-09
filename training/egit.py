# =============================================================================
#  egit.py — CIFAR-10 eğitimi: Shao Fig. 9'un karşılığı (Adım 6)
# -----------------------------------------------------------------------------
#  Modlar:
#    int   : hizli_model (golden'la bit bit aynı aritmetik; RTL golden'la bit bit aynı)
#    float : aynı ağın float32 karşılığı (NITI'nin fp32 referansı gibi: SGD, momentum 0.9)
#  Ağlar (ag_tanimi): vgg16like (Shao IV: max-pool + ardından gelen katman yerine s2 conv; D101 ile son
#    max-pool + FC de tek s2 conv, tamamen konvolüsyonel), vgg16like_d87 (eski D87 sonu: max-pool + FC), vgg16
#    (max-pool'lu; Fig. 9'daki "VGG16" eğrisinin karşılığı), vggsmall7 (NITI Table 5).
#  Kesinti: her epoch sonunda <cikti>/durum.pt; aynı komut + --devam ile son epoch'tan sürer.
#  NITI'den alınanlar (Shao sessiz; NITI hakem, [NITI GitHub]): veri çoğaltma (pad 4 rastgele kırpma +
#    yatay çevirme + normalizasyon, data.py), ağırlık başlatma (xavier uniform -> weight_quant, ti_torch.py),
#    giriş TiFloatToInt8, batch 256, 200 epoch, m_u 5 -> 4 -> 3 (100. ve 150. epoch; ti_vgg.py regime),
#    fp32 referansında lr 0.01 -> 0.001 -> 0.0001 (NITI makalesi §4.3).
#  Hazırlayan: Claude, 04.11.2026 (final/, Adım 6)
#  Kullanım: python egit.py --ag vgg16like --mod int --epoch 200 --cikti results/vgg16like_int
# =============================================================================
import argparse
import csv
import math
import os
import time

import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision
import torchvision.transforms as TR

import hizli_model as H

VERI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "veri")
ORT = [0.49139968, 0.48215827, 0.44653124]
STD = [0.24703233, 0.24348505, 0.26158768]


def ag_tanimi(ad):
    """Katman listesi: ('conv', cout, s[, relu]) | ('M',) | ('fc', cout). ReLU conv'dan sonra (relu verilmezse
    True), fc'den sonra yok."""
    if ad == "vggsmall7":
        cfg = [128, 128, "M", 256, 256, "M", 512, 512, "M"]
        return [("conv", c, 1) if c != "M" else ("M",) for c in cfg] + [("fc", 10)]
    vgg16 = [64, 64, "M", 128, 128, "M", 256, 256, 256, "M", 512, 512, 512, "M", 512, 512, 512, "M"]
    if ad == "vgg16":
        return [("conv", c, 1) if c != "M" else ("M",) for c in vgg16] + [("fc", 10)]
    if ad in ("vgg16like", "vgg16like_d87", "vgg16like_shao"):
        # Shao IV: "replace the max-pooling layer and its subsequent convolutional layer (stride=1)
        # with a convolutional layer (stride=2)".
        L, i = [], 0
        while i < len(vgg16):
            c = vgg16[i]
            if c == "M" and i + 1 < len(vgg16):
                L.append(("conv", vgg16[i + 1], 2))
                i += 2
                continue
            L.append(("M",) if c == "M" else ("conv", c, 1))
            i += 1
        if ad == "vgg16like_shao":
            # Shao IV'ün birebir okuması (23.11, teşhis): kural yalnızca ardında conv olan max-pool'lara uygulanır;
            # son max-pool kalır, ardından VGG [13]'ün 3 FC'si (4096-4096-sınıf; ilk ikisinde ReLU). 13 conv + 3 FC.
            # FC boyu Shao'da yok; VGG [13]'ünki alındı (Ego 23.11). RTL'de FC/pooling yok (D39, karar 1a).
            return L + [("fc", 4096, True), ("fc", 4096, True), ("fc", 10)]
        if ad == "vgg16like_d87":
            # D87 (eski): son max-pool kalır + FC 512 -> 10 (Fig. 8'in Pooling birimi). [Çıkarım]
            return L + [("fc", 10)]
        # D101: son max-pool ve ardından gelen katman (FC) da aynı kuralla tek bir s2 conv olur:
        # 3x3, s2, p1, 512 -> 10 (2x2 -> 1x1), ReLU yok. Ağ tamamen konvolüsyonel, her katman RTL'in
        # modlarında (Ego 05.11, karar 2a). [Çıkarım]
        assert L[-1] == ("M",)
        return L[:-1] + [("conv", 10, 2, False)]
    raise ValueError(ad)


# ----------------------------------------------------------------------------
# int: ağırlık başlatma ve giriş (NITI)
# ----------------------------------------------------------------------------
def weight_quant(Wf):
    r = Wf.abs().max()
    bw = math.ceil(math.log2(r.item()))
    return torch.round(Wf / r * 127).long(), bw - 7


def float_to_int8(x):
    r = x.abs().max().item()
    bw = math.ceil(math.log2(r))
    return torch.round(x * 2.0 ** (7 - bw)).clamp(-128, 127).long(), bw - 7


def baslat_(W, init="xavier"):
    """Ağırlık başlatma. xavier: NITI (D88, varsayılan); he: kaiming uniform, ReLU kazancı (danışman önerisi, 03.12; teşhis).
    Aynı tohumda ikisi aynı rastgele sayıları sabit bir katsayıyla ölçekler: weight_quant'tan sonra int8 ağırlıklar aynı
    kalır, yalnız sw (ölçek üssü) değişir."""
    if init == "xavier":
        nn.init.xavier_uniform_(W)
    elif init == "he":
        nn.init.kaiming_uniform_(W, nonlinearity="relu")
    else:
        raise ValueError(init)


def int_ag_kur(ad, tohum, init="xavier"):
    torch.manual_seed(tohum)
    katmanlar, cin, hw = [], 3, 32
    for t in ag_tanimi(ad):
        if t[0] == "M":
            katmanlar.append(H.Katman("maxpool", relu=False))
            hw //= 2
            continue
        if t[0] == "conv":
            Wf = torch.empty(t[1], cin, 3, 3)
            baslat_(Wf, init)
            k = H.Katman("conv", cin, t[1], t[2], 1, t[3] if len(t) > 3 else True)
            cin = t[1]
            hw = (hw + 2 - 3) // t[2] + 1
        else:
            Wf = torch.empty(t[1], cin * hw * hw)
            baslat_(Wf, init)
            k = H.Katman("fc", cin * hw * hw, t[1], relu=len(t) > 2 and t[2])
            cin, hw = t[1], 1
        W8, sw = weight_quant(Wf)
        k.W, k.sw = W8.to(H.DEV), sw
        katmanlar.append(k)
    return katmanlar


# ----------------------------------------------------------------------------
# float referans
# ----------------------------------------------------------------------------
class FloatAg(nn.Module):
    def __init__(self, ad, init="xavier"):
        super().__init__()
        L, cin, hw = [], 3, 32
        for t in ag_tanimi(ad):
            if t[0] == "M":
                L.append(nn.MaxPool2d(2, 2)); hw //= 2
            elif t[0] == "conv":
                L.append(nn.Conv2d(cin, t[1], 3, t[2], 1, bias=False))
                if len(t) <= 3 or t[3]:
                    L.append(nn.ReLU())
                cin = t[1]; hw = (hw + 2 - 3) // t[2] + 1
            else:
                if not any(isinstance(m, nn.Flatten) for m in L):
                    L.append(nn.Flatten())
                L.append(nn.Linear(cin * hw * hw, t[1], bias=False))
                if len(t) > 2 and t[2]:
                    L.append(nn.ReLU())
                cin, hw = t[1], 1
        if not isinstance(L[-1], nn.Linear):            # tamamen konvolüsyonel (D101): (N, 10, 1, 1) -> (N, 10)
            L.append(nn.Flatten())
        self.ag = nn.Sequential(*L)
        for m in self.modules():
            if isinstance(m, (nn.Conv2d, nn.Linear)):
                baslat_(m.weight, init)

    def forward(self, x):
        return self.ag(x)


def veri(batch, isci=4, test_batch=500):
    egit_tr = TR.Compose([TR.RandomCrop(32, padding=4), TR.RandomHorizontalFlip(), TR.ToTensor(), TR.Normalize(ORT, STD)])
    test_tr = TR.Compose([TR.ToTensor(), TR.Normalize(ORT, STD)])
    e = torchvision.datasets.CIFAR10(VERI, train=True, download=False, transform=egit_tr)
    t = torchvision.datasets.CIFAR10(VERI, train=False, download=False, transform=test_tr)
    return (torch.utils.data.DataLoader(e, batch, shuffle=True, num_workers=isci, pin_memory=True, drop_last=False,
                                        persistent_workers=isci > 0),
            torch.utils.data.DataLoader(t, test_batch, shuffle=False, num_workers=isci, pin_memory=True,
                                        persistent_workers=isci > 0))


def m_u_takvimi(epoch, toplam, bas=5):
    """NITI (VGG-small): 5 bit, 100. epoch'ta 4, 150. epoch'ta 3 (200 epoch). Kısa koşularda aynı oranlar.
    D102: başlangıç ayarlanabilir; 14 katmanlı VGG16(-like) için 3 -> 2 -> 1 (5 ile öğrenmiyor, 05.11 ölçümü)."""
    if epoch >= round(toplam * 0.75):
        return max(1, bas - 2)
    if epoch >= round(toplam * 0.5):
        return max(1, bas - 1)
    return bas


def int_test(katmanlar, yukleyici):
    dogru = n = 0
    with torch.no_grad():
        for x, y in yukleyici:
            A0, s0 = float_to_int8(x.to(H.DEV))
            A, _, _, _ = H.ileri(katmanlar, A0, s0)
            dogru += (A[-1].reshape(len(y), -1).argmax(1).cpu() == y).sum().item()
            n += len(y)
    return 100.0 * dogru / n


class Saglik:
    """Koşu sağlığı (26.11, denetim): aritmetiğe dokunmaz, yalnızca ölçer. Epoch başına katman katman: ölü çıkış kanalı
    (sabit 500 test görüntüsünde hiç > 0 olmayan; ReLU'lu katmanlar), değişen ağırlık oranı, g8 != 0 oranı, en büyük
    B(|Gw|); koşu boyunca en küçük s_a[-1] ve ölü görüntü (son katman E tümden 0) oranı. Alarm eşikleri önceden yazıldı:
    ölü kanal > %10, değişen ağırlık < %0,1 (epoch başına; 26.11 sakat 8. katman %0,04), B(|Gw|) > 54 (int64 sınırına 8 bit), s_a[-1] <= -20 (CLU'da
    g << 11 taşması -26'da). Art arda `dur` epoch alarm → koşu kendini durdurur (13 saati sessiz bir hataya yedirmemek)."""

    def __init__(self, K, test_y, yol, dur):
        self.K, self.dur, self.ust_uste = K, dur, 0
        self.x = next(iter(test_y))[0]                      # test yükleyicisi karıştırmasız → hep aynı 500 görüntü
        self.idx = {id(k): i for i, k in enumerate(K)}
        self._sifirla()
        orj = H._guncelle

        def sar(k, Gw, g8, m_u):
            i = self.idx[id(k)]
            self.nz[i] += int((g8 != 0).sum().item()); self.say[i] += g8.numel()
            self.Bmax[i] = max(self.Bmax[i], int(H.B(Gw.abs().max().view(1)).item()))
            orj(k, Gw, g8, m_u)

        H._guncelle = sar
        yeni = not os.path.exists(yol)
        self.f = open(yol, "a", newline="")
        self.w = csv.writer(self.f)
        if yeni:
            self.w.writerow(["epoch", "olu_kanal_yuzde", "degisen_agirlik_yuzde", "g8_sifirdan_farkli_yuzde", "Bmax_Gw",
                             "s_a_son_min", "olu_goruntu_yuzde", "alarm"])

    def _sifirla(self):
        L = len(self.K)
        self.W0 = [k.W.to(torch.int8) if k.W is not None else None for k in self.K]   # ±127: int8 yeter (int64 kopya ~120 MB VRAM)
        self.nz, self.say, self.Bmax = [0] * L, [0] * L, [0] * L
        self.s_min, self.olu_g, self.n_g = 10 ** 9, 0, 0

    def adim(self, r, N):
        self.s_min = min(self.s_min, int(torch.as_tensor(r["s_a"][-1]).min().item()))
        Es = r["E"][len(self.K)].reshape(N, -1)
        self.olu_g += int((~Es.ne(0).any(1)).sum().item()); self.n_g += N

    def epoch_sonu(self, ep):
        with torch.no_grad():
            A0, s0 = float_to_int8(self.x.to(H.DEV))
            A, _, _, _ = H.ileri(self.K, A0, s0)
        L = len(self.K)
        olu_kanal = [(A[i + 1].amax((0, 2, 3)) == 0).float().mean().item() if self.K[i].relu else 0.0 for i in range(L)]
        del A, A0
        torch.cuda.empty_cache()   # 26.11: bu ileri geçişin önbelleği eğitimi 6 GB'ı aşırdı (964 MB paylaşımlı belleğe taşma, 3. epoch >600 s)
        olu = [100 * v for v in olu_kanal]
        deg = [100 * (k.W.to(torch.int8) != w0).float().mean().item() if w0 is not None else 100.0 for k, w0 in zip(self.K, self.W0)]
        nz = [100 * a / max(1, b) for a, b in zip(self.nz, self.say)]
        alarm = [f"k{i + 1} ölü kanal %{olu[i]:.0f}" for i in range(L) if olu[i] > 10]
        alarm += [f"k{i + 1} değişen ağırlık %{deg[i]:.2f}" for i in range(L) if deg[i] < 0.1]
        alarm += [f"k{i + 1} B(|Gw|) {self.Bmax[i]}" for i in range(L) if self.Bmax[i] > 54]
        if self.s_min <= -20:
            alarm.append(f"s_a[-1] {self.s_min}")
        yuv = lambda v: " ".join(f"{x:.1f}" for x in v)
        self.w.writerow([ep, yuv(olu), yuv(deg), yuv(nz), " ".join(map(str, self.Bmax)), self.s_min,
                         f"{100 * self.olu_g / max(1, self.n_g):.1f}", "; ".join(alarm)])
        self.f.flush()
        print(f"SAGLIK epoch {ep}: " + ("ALARM " + "; ".join(alarm) if alarm else "temiz") +
              f" | ölü kanal max %{max(olu):.0f}, değişen min %{min(deg):.1f}, B max {max(self.Bmax)}, "
              f"s_a[-1] min {self.s_min}, ölü görüntü %{100 * self.olu_g / max(1, self.n_g):.1f}", flush=True)
        self.ust_uste = self.ust_uste + 1 if alarm else 0
        self._sifirla()
        return self.dur > 0 and self.ust_uste >= self.dur


def model_kur(a):
    """float: FloatAg; karma: aynı başlatmayla KarmaAg (aynı tohumda float koşuyla birebir aynı ana ağırlıklar)."""
    if a.mod == "karma":
        from karma import KarmaAg          # karma.py egit'i içe aktarır; döngüsel içe aktarmayı önlemek için burada
        assert a.init == "xavier", "--init he karma modda desteklenmiyor"
        return KarmaAg(a.ag, a.bp_int, gms=not a.gms_yok, goruntu=a.goruntu_G).to(H.DEV)
    return FloatAg(a.ag, a.init).to(H.DEV)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ag", default="vgg16like")
    ap.add_argument("--mod", default="int", choices=["int", "float", "karma"],
                    help="karma: int ileri + float geri/güncelleme (öğrenme etabı teşhisi, karma.py)")
    ap.add_argument("--bp_int", action="store_true", help="karma: geri geçişin hatası da int8 (T2)")
    ap.add_argument("--gms_yok", action="store_true", help="karma: SRU ortak G yok, grup başına ölçek (GMS teşhisi)")
    ap.add_argument("--goruntu_G", action="store_true", help="karma/int: GMS ortak G görüntü başına (batch boyunca değil)")
    ap.add_argument("--epoch", type=int, default=200)
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--tohum", type=int, default=1)
    ap.add_argument("--grup", type=int, default=16, help="SRU grup boyu (D76); 0 = tensör başına (NITI tarzı)")
    ap.add_argument("--doyma", action="store_true", help="SRU ±127 doyması (D38; ablasyon)")
    ap.add_argument("--alt", default="shao", choices=["shao", "niti"], help="Alg. 1 satır 6 alt yarısı (SRU-a1)")
    ap.add_argument("--ae", default="alg1", choices=["alg1", "round"], help="a/e yuvarlaması (D33; round = NITI)")
    ap.add_argument("--grup_g", type=int, default=-1, help="g (WG) için SRU grup boyu; -1 = --grup (C2c teşhisi, 06.12)")
    ap.add_argument("--g_lms", type=int, default=0, help="g (WG) LMS hedefi; 0 = m_u. 7: m_u'ya GMS'te inilir (C2d teşhisi, 06.12)")
    ap.add_argument("--gms_yuv", default="alg1", choices=["alg1", "round"],
                    help="int, batch G: GMS aşamasının yuvarlaması; round yalnızca teşhis (C2b′, 06.12)")
    ap.add_argument("--cikti", default="results/deneme")
    ap.add_argument("--olcum", type=int, default=0, help=">0: yalnızca bu kadar adımın süresini ölç")
    ap.add_argument("--devam", action="store_true", help="çıktı klasöründeki durum.pt'den sürdür")
    ap.add_argument("--mu", type=int, default=5, help="m_u takviminin başlangıcı (NITI 5; D102: VGG16(-like) için 3)")
    ap.add_argument("--test_batch", type=int, default=500, help="test batch'i (int: giriş ölçeği batch başına, D23)")
    ap.add_argument("--log", default="", help="çıktıyı bu dosyaya yaz (konsolsuz pythonw koşusu için)")
    ap.add_argument("--isci", type=int, default=2, help="veri yükleyici işçi sayısı (her biri ~0,76 GB RAM, 05.11)")
    ap.add_argument("--guncelleme", default="shao", choices=["shao", "sr", "kesir", "sr_kesir"],
                    help="ağırlık güncellemesi (hizli_model._guncelle); sr/kesir/sr_kesir yalnızca teşhis deneyi (10.11, 04.12)")
    ap.add_argument("--kesir", type=int, default=3, help="--guncelleme kesir: ağırlığın ek alt bit sayısı")
    ap.add_argument("--dur", type=int, default=0, help=">0: takvim --epoch'a göre kalır, bu kadar epoch sonra durur")
    ap.add_argument("--init", default="xavier", choices=["xavier", "he"],
                    help="ağırlık başlatma (D88: xavier = NITI); he yalnızca teşhis deneyi (danışman, 03.12)")
    ap.add_argument("--saglik_dur", type=int, default=2,
                    help="int: <cikti>/saglik.csv her epoch yazılır; art arda bu kadar epoch alarm → dur (0: durma)")
    a = ap.parse_args()
    if a.log:     # konsolsuz (pythonw) koşu için: çıktı ve hatalar dosyaya
        import sys
        sys.stdout = sys.stderr = open(a.log, "a", buffering=1, encoding="utf-8")
    H.GRUP, H.DOYMA, H.YUVARLAMA_AE, H.ALT_YARI = a.grup, a.doyma, a.ae, a.alt
    H.GMS_YUV = a.gms_yuv
    H.GRUP_G = None if a.grup_g < 0 else a.grup_g
    H.G_LMS = a.g_lms or None
    H.GUNCELLEME, H.KESIR = a.guncelleme, a.kesir
    H.GORUNTU_G = a.goruntu_G and a.mod == "int"   # tam int: görüntü başına G (24.11, teşhis)
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cuda.matmul.allow_tf32 = False
    os.makedirs(a.cikti, exist_ok=True)

    if a.olcum:
        x = torch.randn(a.batch, 3, 32, 32, device=H.DEV)
        y = torch.randint(0, 10, (a.batch,), device=H.DEV)
        if a.mod == "int":
            K = int_ag_kur(a.ag, a.tohum, a.init)
            for i in range(a.olcum + 1):
                if i == 1:
                    torch.cuda.synchronize(); t0 = time.time()
                A0, s0 = float_to_int8(x)
                H.egitim_adimi(K, A0, s0, y, 5)
        else:
            m = model_kur(a); opt = torch.optim.SGD(m.parameters(), 0.01, momentum=0.9)
            for i in range(a.olcum + 1):
                if i == 1:
                    torch.cuda.synchronize(); t0 = time.time()
                opt.zero_grad(); F.cross_entropy(m(x), y).backward(); opt.step()
        torch.cuda.synchronize()
        s = (time.time() - t0) / a.olcum
        print(f"OLCUM GPU belleği en çok {torch.cuda.max_memory_allocated() / 2**30:.2f} GB")
        print(f"OLCUM {a.ag} {a.mod}: adım {s:.3f} s, epoch (196 adım) ~{s * 196 / 60:.1f} dk, "
              f"{a.epoch} epoch ~{s * 196 * a.epoch / 3600:.1f} saat")
        return

    egit_y, test_y = veri(a.batch, a.isci, a.test_batch)
    if a.mod == "int":
        K = int_ag_kur(a.ag, a.tohum, a.init)
    else:
        torch.manual_seed(a.tohum)
        m = model_kur(a)
        opt = torch.optim.SGD(m.parameters(), 0.01, momentum=0.9)
        sched = torch.optim.lr_scheduler.MultiStepLR(opt, [round(a.epoch * 0.5), round(a.epoch * 0.75)], 0.1)
    # Kesintiye karşı: her epoch sonunda durum.pt (ağırlıklar, RNG durumları); --devam ile son epoch'tan sürer
    durum_yolu = os.path.join(a.cikti, "durum.pt")
    ilk_ep = 0
    assert not (a.devam and a.mod == "karma"), "--devam karma modda desteklenmiyor"
    if a.devam and os.path.exists(durum_yolu):
        d = torch.load(durum_yolu, map_location="cpu", weights_only=False)
        assert d["ag"] == a.ag and d["mod"] == a.mod and d["epoch_toplam"] == a.epoch             and d.get("init", "xavier") == a.init, "durum.pt başka bir koşunun"
        ilk_ep = d["epoch"]
        if a.mod == "int":
            for k, (W, sw) in zip(K, d["agirlik"]):
                if W is not None:
                    k.W, k.sw = W.to(H.DEV), sw
            # Kesir bitli ağırlık (H._guncelle'nin Wk'si; 25.11'den önceki durum.pt'lerde yok → kesir bitleri bir kez
            # sıfırlanır, ağırlık başına ≤ ±0,5 LSB). Kayıttaki kesir farklıysa ölçek tutmaz, yüklenmez.
            if d.get("Wk") is not None and d.get("kesir") == H.KESIR and H.GUNCELLEME in ("kesir", "sr_kesir"):
                for k, Wk in zip(K, d["Wk"]):
                    if Wk is not None:
                        k.Wk = Wk.to(H.DEV)
                        assert torch.equal(((k.Wk + (1 << (H.KESIR - 1))) >> H.KESIR).clamp(-127, 127), k.W), \
                            "Wk ile W tutarsız"
                print("DEVAM: Wk (kesir bitleri) yüklendi", flush=True)
            else:
                print("DEVAM: Wk yok veya kesir farklı → kesir bitleri sıfırdan", flush=True)
        else:
            m.load_state_dict(d["model"]); opt.load_state_dict(d["opt"]); sched.load_state_dict(d["sched"])
        torch.set_rng_state(d["rng"])
        if torch.cuda.is_available():
            torch.cuda.set_rng_state(d["rng_cuda"])
        # Not: sürdürülen koşu kesintisiz koşuyla bit bit aynı değil (veri karıştırma ve çoğaltma işçileri yeni
        # tohumla başlar); aritmetik aynı, yalnızca rastgele veri sırası farklı. Hangi epoch'ta sürdürüldüğü kaydedilir.
        with open(os.path.join(a.cikti, "devam_kaydi.txt"), "a") as f:
            f.write(f"{ilk_ep}. epoch'tan sonra sürdürüldü, {time.strftime('%Y-%m-%d %H:%M')}\n")
        print(f"DEVAM: {ilk_ep}. epoch'tan sonra", flush=True)
    egri_yolu = os.path.join(a.cikti, "egri.csv")
    eski = []
    if ilk_ep:
        # CSV satırı durum.pt'den önce yazılıyor: kesinti ikisinin arasına düşerse son satır tekrarlanmasın
        with open(egri_yolu, newline="") as f:
            eski = [s for s in list(csv.reader(f))[1:] if s and int(s[0]) <= ilk_ep]
    kayit = open(egri_yolu, "w", newline="")
    yaz = csv.writer(kayit)
    yaz.writerow(["epoch", "egitim_dogruluk", "test_dogruluk", "test_hata", "sure_s", "m_u"])
    yaz.writerows(eski)
    saglik = Saglik(K, test_y, os.path.join(a.cikti, "saglik.csv"), a.saglik_dur) if a.mod == "int" else None
    for ep in range(ilk_ep, a.epoch):
        t0 = time.time()
        dogru = n = 0
        mu = m_u_takvimi(ep, a.epoch, a.mu)
        for x, y in egit_y:
            x, y = x.to(H.DEV, non_blocking=True), y.to(H.DEV, non_blocking=True)
            if a.mod == "int":
                A0, s0 = float_to_int8(x)
                r = H.egitim_adimi(K, A0, s0, y, mu)
                tahmin = r["A"][-1].reshape(len(y), -1).argmax(1)
                saglik.adim(r, len(y))
            else:
                m.train(); opt.zero_grad()
                out = m(x); F.cross_entropy(out, y).backward(); opt.step()
                tahmin = out.argmax(1)
            dogru += (tahmin == y).sum().item(); n += len(y)
        if a.mod == "int":
            td = int_test(K, test_y)
            torch.cuda.empty_cache()     # testin bellek bloklarını bırak (6 GB'ta önbellek şişmesi → taşma, 25.11)
        else:
            sched.step(); m.eval(); td_d = td_n = 0
            with torch.no_grad():
                for x, y in test_y:
                    td_d += (m(x.to(H.DEV)).argmax(1).cpu() == y).sum().item(); td_n += len(y)
            td = 100.0 * td_d / td_n
        sure = time.time() - t0
        yaz.writerow([ep + 1, f"{100.0 * dogru / n:.2f}", f"{td:.2f}", f"{100 - td:.2f}", f"{sure:.0f}", mu])
        kayit.flush()
        d = dict(ag=a.ag, mod=a.mod, epoch_toplam=a.epoch, init=a.init, epoch=ep + 1, rng=torch.get_rng_state(),
                 rng_cuda=torch.cuda.get_rng_state() if torch.cuda.is_available() else None)
        if a.mod == "int":
            d["agirlik"] = [(k.W.cpu() if k.W is not None else None, k.sw if k.W is not None else None) for k in K]
            d["Wk"] = [(k.Wk.cpu() if getattr(k, "Wk", None) is not None else None) for k in K]
            d["kesir"] = H.KESIR
        else:
            d.update(model=m.state_dict(), opt=opt.state_dict(), sched=sched.state_dict())
        torch.save(d, durum_yolu + ".gecici")
        os.replace(durum_yolu + ".gecici", durum_yolu)
        print(f"epoch {ep + 1}/{a.epoch}: eğitim {100.0 * dogru / n:.2f}%, test {td:.2f}%, {sure:.0f} s, m_u {mu}", flush=True)
        if saglik is not None and saglik.epoch_sonu(ep + 1):
            print(f"SAGLIK DUR: art arda {a.saglik_dur} epoch alarm, koşu durduruldu (durum.pt {ep + 1}. epoch)", flush=True)
            break
        if a.dur and ep + 1 >= a.dur:
            break
    kayit.close()


if __name__ == "__main__":
    main()
