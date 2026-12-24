# =============================================================================
#  gops_modeli.py — Faz 5: Table II'nin GOPS'u için RTL'in çevrim modeli (D108)
# -----------------------------------------------------------------------------
#  Shao (ISVLSI 2021) GOPS'u nasıl hesapladığını yazmıyor (yalnızca Table II: 200 MHz'de 771 GOPS). Burada:
#    tepe  = 2304 MAC × 2 işlem × 200 MHz = 921,6 GOPS (256 PE × 9 MAC, Fig. 2 / Fig. 8)
#    etkin = bir eğitim adımının yararlı işlem sayısı (2 × MAC; FP + BP + WG) / adımın süresi (çevrim / 200 MHz)
#  Adımın çevrimi: FSM'in komut listesi (dizi_sistem_golden.komut_sablonu ile aynı döngüler, burada analitik
#  sayılır) × komut başına çevrim formülü. Formül RTL'den (on_getirme.v / dizi_motoru.v / sistem_dizi.v'nin
#  durum sırası) çıkarıldı ve tb_sistem_dizi'nin komut izine (komut_cevrim.txt, ag1–ag6 ve ag9) karşı
#  komut komut doğrulanır: sapma 0 olmalı (--iz ile).
#  Varsayım (sınırlama): bütün veri çip üstü tamponlarda (harici bellek / DDR yok, Shao da anlatmıyor);
#  VGG16-like batch 256'nın verisi gerçekte 824 RAMB36'ya sığmaz. Sayı yalnızca hesap + çip üstü yükleme süresi.
#  Yazan: Claude, 06.11.2026 (Faz 5)
#  Çalıştırma: python gops_modeli.py [--iz <komut_cevrim.txt>]
# =============================================================================
import argparse, os

NB = 16
F_HZ = 200e6
MAC_SAYISI = 256 * 9
V = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vectors")
ALT = ["", "ag2", "ag3", "ag4", "ag5", "ag6", "ag9"]


def tavan(a, b):
    return -(-a // b)


def katman(cin, cout, h, w, s, p, relu=1):
    ho = (h + 2 * p - 3) // s + 1
    wo = (w + 2 * p - 3) // s + 1
    return dict(cin=cin, cout=cout, h=h, w=w, s=s, p=p, relu=relu, ho=ho, wo=wo)


def T_fw(k):            # on_getirme.v g_Tfw (FP / WG akış boyu)
    w2p = k["w"] + 2 * k["p"]
    return (w2p + 1) // 2 + 1 if k["s"] == 2 else w2p


def T_b(k):             # on_getirme.v g_Tb (BP akış boyu)
    return k["wo"] + 2 if k["s"] == 2 else k["wo"] + 4 - 2 * k["p"]


def n_bp(k):            # BP geçiş sayısı (sistem_golden.bp_gecis_sayisi, on_getirme.v g_np)
    return k["h"] if k["s"] == 1 else (k["h"] + k["p"] + 1) // 2


# ---- komut başına çevrim (önceki komutun kom_bitti'sinden bu komutunkine) ----
# DİZİ: motor M_BOS→M_ONGET + ön-getirme yükleme (AGR, SATIR, [HATA], BEKLE) + akış T + motorun sonu
# (M_SON1 / M_BEK / M_SON) + yürütücünün Y_DIZI → Y_BITTI → Y_BEKLE + FSM'in komut geçişi.
#   FP: 12 + w·⌈h/16⌉ + T_fw              (AGR 1 okuma; SATIR: kanalın bütün haritası, banklar paralel)
#   BP: 27 + wo·⌈ho/16⌉ + T_b             (AGR 16 ardışık okuma); s2'nin son geçişinde (o = cout−1) M_BP2:
#       4·(T_b − 1) çevrim, etkin satır > 8 ise ×2 (iki yarı)
#   WG: 11 + w + wo + T_fw                (SATIR 1 tur + HATA 1 tur); ilk'te +1 (M_WGRST), son'da +9 (M_WG)
# Diğerleri sabit: ÖLÇEK, SA, İŞ_BAŞLA, BİTTİ 4; CLU 85 (10 sınıf); WU 15.
SABIT = {2: 4, 4: 4, 5: 85, 6: 15, 7: 4, 8: 4}


def dizi_cevrimi(faz, k, z, ilk, son):
    if faz == 0:
        return 12 + k["w"] * tavan(k["h"], NB) + T_fw(k)
    if faz == 1:
        c = 27 + k["wo"] * tavan(k["ho"], NB) + T_b(k)
        if son and k["s"] == 2:
            nr = min(NB, n_bp(k) - NB * z)
            c += 4 * (T_b(k) - 1) * (2 if nr > 8 else 1)
        return c
    return 11 + k["w"] + k["wo"] + T_fw(k) + (1 if ilk else 0) + (9 if son else 0)


def adim(K, B, dokum=None):
    """Bir eğitim adımı: komut listesi analitik (dizi_sistem_golden.is_komutlari / komut_sablonu döngüleri).
    Döner: toplam çevrim, döküm (akış / yükleme+ek / sabit komutlar), MAC sayısı.
    dokum (dict) verilirse (katman, faz) başına {cevrim, akis, mac} doldurulur; faz 0 FP, 1 BP, 2 WG (18.12)."""
    L = len(K)
    top = akis = sabit = 0
    mac = 0
    n_kom = 0

    def is_(faz, l):
        nonlocal top, akis, sabit, n_kom
        k = K[l - 1]
        top0, akis0 = top, akis
        top += SABIT[8] + SABIT[2]; sabit += SABIT[8] + SABIT[2]; n_kom += 2      # İŞ_BAŞLA + ÖLÇEK
        if faz == 0:
            n = tavan(k["cout"], NB) * B * tavan(k["ho"], NB) * k["cin"]
            top += n * dizi_cevrimi(0, k, 0, 0, 0); akis += n * T_fw(k); n_kom += n
        elif faz == 1:
            for z in range(tavan(n_bp(k), NB)):
                n = tavan(k["cin"], NB) * B
                top += n * ((k["cout"] - 1) * dizi_cevrimi(1, k, z, 0, 0) + dizi_cevrimi(1, k, z, 0, 1))
                akis += n * k["cout"] * T_b(k); n_kom += n * k["cout"]
        else:
            kk = tavan(k["cin"], NB) * tavan(k["cout"], NB)
            n = B * k["ho"]                                    # (k0, k1) başına; ilk ve son birer kez
            top += kk * (n * dizi_cevrimi(2, k, 0, 0, 0) + 1 + 9)
            akis += kk * n * T_fw(k); n_kom += kk * n
        if dokum is not None:
            dokum[(l, faz)] = dict(cevrim=top - top0, akis=akis - akis0,
                                   mac=B * k["ho"] * k["wo"] * k["cout"] * k["cin"] * 9)

    for l in range(1, L + 1):
        is_(0, l)
        top += SABIT[4]; sabit += SABIT[4]; n_kom += 1                               # SA
    top += B * SABIT[5]; sabit += B * SABIT[5]; n_kom += B                           # CLU
    for l in range(L, 0, -1):
        k = K[l - 1]
        if l > 1:
            is_(1, l)
        is_(2, l)
        n = tavan(k["cout"], NB) * k["cin"]
        top += n * SABIT[6]; sabit += n * SABIT[6]; n_kom += n                       # WU
    top += SABIT[7]; sabit += SABIT[7]; n_kom += 1                                   # BİTTİ
    for l, k in enumerate(K, 1):
        m = B * k["ho"] * k["wo"] * k["cout"] * k["cin"] * 9
        mac += m * (3 if l > 1 else 2)                     # FP + WG (+ BP, ilk katmanda yok)
    return dict(cevrim=top, akis=akis, sabit=sabit, yukleme_ek=top - akis - sabit, mac=mac, n_kom=n_kom)


def yapilandirma(alt):
    s = open(os.path.join(V, alt, "ag_yapilandirma.txt")).read().split("\n")
    L, B = map(int, s[0].split()[:2])
    K = []
    for i in range(L):
        cin, cout, h, w, st, p, relu, _ = map(int, s[1 + i].split())
        K.append(katman(cin, cout, h, w, st, p, relu))
    return B, K


def vgg16like():
    """D101: VGG16-like, tamamen konvolüsyonel (egit.py ag_tanimi('vgg16like') ile aynı sıra), CIFAR-10 32×32."""
    cfg = [(64, 1), (64, 1), (128, 2), (128, 1), (256, 2), (256, 1), (256, 1), (512, 2), (512, 1), (512, 1),
           (512, 2), (512, 1), (512, 1), (10, 2)]
    K, cin, h = [], 3, 32
    for i, (cout, s) in enumerate(cfg):
        k = katman(cin, cout, h, h, s, 1, 0 if i == len(cfg) - 1 else 1)
        K.append(k)
        cin, h = cout, k["ho"]
    assert len(K) == 14 and K[-1]["ho"] == 1
    return K


def iz_dogrula(yol):
    AG = [yapilandirma(a) for a in ALT]
    hata = n = 0
    top = [0] * len(ALT)
    for sat in open(yol):
        v = list(map(int, sat.split()))
        if len(v) != 12:
            continue
        ag, op, faz, l, b, x, y, z, a1, a2, a3, cev = v
        B, K = AG[ag]
        bek = dizi_cevrimi(faz, K[l - 1], z, a1, a2) if op == 1 else SABIT[op]
        n += 1; top[ag] += cev
        if bek != cev:
            hata += 1
            if hata <= 5:
                print("  SAPMA:", v, "model", bek)
    for i, a in enumerate(ALT):
        B, K = AG[i]
        m = adim(K, B)["cevrim"]
        print(f"  {a or 'ag1'}: iz {top[i]} çevrim, analitik model {m}" + ("" if m == top[i] else "  <-- FARK"))
        hata += (m != top[i])
    print(f"IZ: {n} komut, {hata} sapma")
    return hata


def dokum_yaz(K, B):
    """Katman × faz: adımın çevriminden pay, o işin içinde akış payı, akışta MAC doluluğu, işin MAC kullanımı."""
    d = {}
    r = adim(K, B, d)
    C = r["cevrim"]
    ad = {0: "FP", 1: "BP", 2: "WG"}
    print(f"\nDöküm (batch {B}): pay = adımın çevriminden; akış = işin çevriminde akış; dolu = akışta MAC doluluğu;"
          f" kullanım = işin MAC'i / (2304 × işin çevrimi)")
    print(f"{'katman':>6} {'cin>cout':>9} {'harita':>6} {'s':>2} | " +
          " | ".join(f"{ad[f]:>2} pay  akış  dolu kull." for f in range(3)))
    fazt = {f: dict(cevrim=0, akis=0, mac=0) for f in range(3)}
    for l, k in enumerate(K, 1):
        satir = f"{l:>6} {k['cin']:>4}>{k['cout']:<4} {k['h']:>3}x{k['w']:<2} {k['s']:>2} | "
        hucre = []
        for f in range(3):
            v = d.get((l, f))
            if v is None:
                hucre.append(f"{'—':>27}")
                continue
            for x in fazt[f]:
                fazt[f][x] += v[x]
            hucre.append(f"{100 * v['cevrim'] / C:5.1f}% {100 * v['akis'] / v['cevrim']:4.0f}% "
                         f"{100 * v['mac'] / (MAC_SAYISI * v['akis']):4.0f}% {100 * v['mac'] / (MAC_SAYISI * v['cevrim']):4.1f}%")
        print(satir + " | ".join(hucre))
    for f in range(3):
        v = fazt[f]
        print(f"  {ad[f]} toplam: pay {100 * v['cevrim'] / C:.1f}%, akış {100 * v['akis'] / v['cevrim']:.1f}%, "
              f"dolu {100 * v['mac'] / (MAC_SAYISI * v['akis']):.1f}%, kullanım {100 * v['mac'] / (MAC_SAYISI * v['cevrim']):.1f}%")
    kalan = C - sum(v["cevrim"] for v in d.values())
    print(f"  SA + CLU + WU + BİTTİ: {100 * kalan / C:.2f}%")


def batch_acilimi(K, B):
    """Shao III-D: girişler PE satırlarına "batch or row" açılır; RTL yalnız satır açar (D72). FP / BP'de boş satırlar
    batch'in örnekleriyle doldurulsaydı: (toplam çevrim, akış çevrimi). RTL'de yok; geçiş başına çevrim aynı kalır, geçiş
    sayısı m'de bire iner. m örneğin satırlarının ayrı banklarda durduğu varsayılır."""
    r = adim(K, B)
    top, akis = r["cevrim"], r["akis"]
    for l, k in enumerate(K, 1):
        for faz, sat, har, w, sabit, T, ic in ((0, k["ho"], k["h"], k["w"], 12, T_fw(k), tavan(k["cout"], NB) * k["cin"]),
                                               (1, n_bp(k), k["ho"], k["wo"], 27, T_b(k), tavan(k["cin"], NB) * k["cout"])):
            if sat > NB or (faz == 1 and l == 1):
                continue
            m = next(m for m in (16, 8, 4, 2, 1) if m * sat <= NB)
            once, sonra = ic * B, ic * tavan(B, m)
            top += sonra * (sabit + w * tavan(m * har, NB) + T) - once * (sabit + w * tavan(har, NB) + T)
            akis += (sonra - once) * T
    return top, akis


def yukleme_yaz(K, B):
    """Yükleme + komut başı/sonu payının (D108'in %79,9'u) bileşenleri, faz başına (18.12). dizi_cevrimi'nin
    terimleri: harita = w·⌈h/16⌉ (FP) / wo·⌈ho/16⌉ (BP) / w + wo (WG); ağırlık okuma (AGR) = FP 1, BP 16
    (formül yorumundaki okuma sayıları); M_BP2 = s2 BP'nin son geçiş eki; ek = sabitin geri kalanı."""
    d = {f: dict(harita=0, agirlik=0, ek=0, bp2=0, akis=0) for f in range(3)}

    def kom(faz, k, z, ilk, son, n):
        c = dizi_cevrimi(faz, k, z, ilk, son)
        har, agr, ak = [(k["w"] * tavan(k["h"], NB), 1, T_fw(k)), (k["wo"] * tavan(k["ho"], NB), 16, T_b(k)),
                        (k["w"] + k["wo"], 0, T_fw(k))][faz]
        bp2 = c - (27 + har + ak) if faz == 1 else 0
        for ad, v in (("harita", har), ("agirlik", agr), ("akis", ak), ("bp2", bp2),
                      ("ek", c - har - agr - ak - bp2)):
            d[faz][ad] += n * v

    for k in K:
        kom(0, k, 0, 0, 0, tavan(k["cout"], NB) * B * tavan(k["ho"], NB) * k["cin"])
    for l in range(len(K), 0, -1):
        k = K[l - 1]
        if l > 1:
            for z in range(tavan(n_bp(k), NB)):
                n = tavan(k["cin"], NB) * B
                kom(1, k, z, 0, 0, n * (k["cout"] - 1)); kom(1, k, z, 0, 1, n)
        kk, n = tavan(k["cin"], NB) * tavan(k["cout"], NB), B * k["ho"]
        kom(2, k, 0, 1, 0, kk); kom(2, k, 0, 0, 0, kk * (n - 2)); kom(2, k, 0, 0, 1, kk)
    r = adim(K, B)
    C = r["cevrim"]
    top = {a: sum(d[f][a] for f in range(3)) for a in d[0]}
    assert top["akis"] == r["akis"] and top["harita"] + top["agirlik"] + top["ek"] + top["bp2"] == r["yukleme_ek"]
    print(f"\nYükleme + komut başı/sonu kırılımı, batch {B} (çevrimin yüzdesi):")
    print("           harita  ağırlık(AGR)  komut ek  M_BP2   | akış")
    for f, ad in enumerate(["FP", "BP", "WG", "toplam"]):
        v = top if f == 3 else d[f]
        print(f"  {ad:7s} " + "  ".join(f"{100 * v[a] / C:9.1f}%" for a in ("harita", "agirlik", "ek", "bp2"))
              + f"  | {100 * v['akis'] / C:5.1f}%")
    print(f"  = yükleme + ek {100 * r['yukleme_ek'] / C:.1f}%, sabit komutlar {100 * r['sabit'] / C:.1f}%")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iz", help="tb_sistem_dizi'nin komut_cevrim.txt'si ")
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--dokum", action="store_true", help="katman × faz çevrim dökümü (18.12)")
    ap.add_argument("--yukleme", action="store_true", help="yükleme + komut başı/sonu kırılımı (18.12)")
    a = ap.parse_args()
    if a.iz:
        iz_dogrula(a.iz)
    K = vgg16like()
    r = adim(K, a.batch)
    t = r["cevrim"] / F_HZ
    tepe = MAC_SAYISI * 2 * F_HZ / 1e9
    etkin = 2 * r["mac"] / t / 1e9
    print(f"\nVGG16-like (D101), batch {a.batch}, bir eğitim adımı (FP + CLU + BP + WG + WU):")
    print(f"  komut {r['n_kom']:,}, çevrim {r['cevrim']:,} -> {t * 1e3:.1f} ms @ 200 MHz"
          f" (epoch = 196 adım -> {196 * t:.0f} s)")
    print(f"  döküm: akış {100 * r['akis'] / r['cevrim']:.1f}%, yükleme + komut başı/sonu "
          f"{100 * r['yukleme_ek'] / r['cevrim']:.1f}%, sabit komutlar {100 * r['sabit'] / r['cevrim']:.1f}%")
    print(f"  MAC {r['mac']:,} -> {2 * r['mac'] / 1e9:.2f} GOP")
    print(f"  tepe {tepe:.1f} GOPS, etkin {etkin:.1f} GOPS ({100 * etkin / tepe:.1f}% tepe); Shao 771 GOPS")
    print(f"  akış çevrimlerinde MAC kullanımı: {100 * r['mac'] / (MAC_SAYISI * r['akis']):.1f}%")
    # Neden analizi (tasarım değişikliği değil), iki tavan (19.12; 06.11'deki "tam örtüşseydi" etiketi (b)'ye aitti):
    #  (a) yalnız örtüşme (D50'de yok): süre = max(akış dışı, akış); toplam üzerinden, komut başına max'tan iyimser,
    #      satır register'larının çift tamponlanmasını ister; (b) yükleme işi sıfır: süre = akış.
    for ad, c in (("yalnız örtüşme", max(r["cevrim"] - r["akis"], r["akis"])), ("yükleme işi sıfır", r["akis"])):
        print(f"  üst sınır, {ad} ({r['cevrim'] / c:.3f}x): " + ", ".join(
            f"{2 * r['mac'] / (c / f) / 1e9:.1f} GOPS @ {f / 1e6:.0f} MHz" for f in (F_HZ, 40e6)))
    top, akis = batch_acilimi(K, a.batch)
    for ad, c in (("", top), (" + yükleme işi sıfır", akis)):
        print(f"  satırlara batch açılsaydı{ad} ({r['cevrim'] / c:.2f}x): {2 * r['mac'] / (c / F_HZ) / 1e9:.1f} GOPS @ 200 MHz")
    fp1 = sum(k["ho"] * k["wo"] * k["cout"] * k["cin"] * 9 for k in K)
    print(f"  (kontrol: bir görüntünün FP MAC'i {fp1 / 1e6:.1f} M)")
    if a.dokum:
        dokum_yaz(K, a.batch)
    if a.yukleme:
        yukleme_yaz(K, a.batch)


if __name__ == "__main__":
    main()
