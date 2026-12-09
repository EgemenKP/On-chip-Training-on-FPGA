"""Test–eğitim eğrisi (04.12; GPU yok, yalnızca egri.csv okur, eğitim yok).
Soru: int8'in float'a kalan açığı yavaş öğrenmeden mi (aynı eğitim doğruluğuna geç varmak), yoksa genellemeden mi
(aynı eğitim doğruluğunda daha düşük test) geliyor?
Yöntem: epoch'lar eğitim doğruluğuna göre 2 puanlık kutulara konur; kutu başına test ortalaması. Aynı kutuda koşular
arası test farkı = hızdan bağımsız genelleme farkı.
Uyarı: egitim_dogruluk epoch içi akan ortalama (augmentation'lı, ağırlıklar değişirken; egit.py:385-398). Koşular arası
karşılaştırma geçerli, mutlak açık yaklaşık. Temiz eğitim seti ölçümü ayrı iş (checkpoint + augmentation'sız 50k).
Kullanım (training/ içinden): python diagnostics/olc_genelleme_egrisi.py
Çıktı: results/genelleme_egrisi.txt, results/genelleme_egrisi.png"""
import csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

KOSULAR = [  # (etiket, klasör, renk) — kategorik sıra sabit: mavi, turuncu, su yeşili, sarı
    ("float", "results/vgg16like_float200", "#257de0"),
    ("int8 sr_kesir", "results/sr_kesir200", "#f47230"),
    ("int8 t200", "results/t200_sifirdan_mu5_k4", "#00b894"),
    ("int8 t200 tohum2", "results/t200_tohum2", "#f2a600"),
]
KUTU = 2.0


def oku(klasor):
    with open(os.path.join(klasor, "egri.csv"), newline="") as f:
        return [(int(r["epoch"]), float(r["egitim_dogruluk"]), float(r["test_dogruluk"])) for r in csv.DictReader(f)]


veri = {ad: oku(k) for ad, k, _ in KOSULAR}
kutular = {}
for ad, satirlar in veri.items():
    for ep, tr, te in satirlar:
        kutular.setdefault(int(tr // KUTU), {}).setdefault(ad, []).append(te)

adlar = [ad for ad, _, _ in KOSULAR]
satirlar_txt = [f"Test–eğitim eğrisi ({KUTU:.0f} puanlık eğitim doğruluğu kutuları; hücre: test ort. [epoch sayısı])",
                "epoch sayıları: " + ", ".join(f"{ad} ep1–{veri[ad][-1][0]}" for ad in adlar), "",
                f"{'eğitim':>11} | " + " | ".join(f"{ad:>16}" for ad in adlar) + " | sr−float  t200−float  sr−t200"]
for k in sorted(kutular):
    h = kutular[k]
    ort = {ad: sum(h[ad]) / len(h[ad]) for ad in adlar if ad in h}
    hucre = [f"{ort[ad]:9.2f} [{len(h[ad]):3d}]" if ad in ort else f"{'–':>15}" for ad in adlar]
    fark = lambda a, b: f"{ort[a] - ort[b]:+7.2f}" if a in ort and b in ort else f"{'–':>7}"
    satirlar_txt.append(f"{k * KUTU:5.0f}–{k * KUTU + KUTU:<4.0f} | " + " | ".join(f"{c:>16}" for c in hucre) +
                        f" | {fark('int8 sr_kesir', 'float')}    {fark('int8 t200', 'float')}  {fark('int8 sr_kesir', 'int8 t200')}")
metin = "\n".join(satirlar_txt)
print(metin)
with open("results/genelleme_egrisi.txt", "w", encoding="utf-8") as f:
    f.write(metin + "\n")

# Grafik: tek eksen, 2 px çizgi, doğrudan etiket + lejant, sönük ızgara; y = x çizgisi = sıfır açık
fig, ax = plt.subplots(figsize=(7.5, 5.2), dpi=150)
for ad, _, renk in KOSULAR:
    tr = [r[1] for r in veri[ad]]; te = [r[2] for r in veri[ad]]
    ax.plot(tr, te, color=renk, lw=2, label=f"{ad} (ep1–{veri[ad][-1][0]})", solid_capstyle="round")
    ax.annotate(ad, (tr[-1], te[-1]), xytext=(6, {"int8 t200 tohum2": 6, "int8 t200": -6}.get(ad, 0)), textcoords="offset points", va="center", fontsize=9, color="#333333")
ax.plot([30, 100], [30, 100], color="#9c9c9c", lw=1, ls="--")
ax.annotate("eğitim = test (açık yok)", (71, 74.5), fontsize=8, color="#6b6b6b", rotation=40)
ax.set_xlim(30, 104); ax.set_ylim(30, 90)
ax.set_xlabel("eğitim doğruluğu (%, epoch içi ortalama)", color="#333333")
ax.set_ylabel("test doğruluğu (%)", color="#333333")
ax.set_title("Aynı eğitim doğruluğunda test: float ve int8", fontsize=11, color="#111111", loc="left")
ax.grid(True, color="#e6e6e6", lw=0.8); ax.set_axisbelow(True)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color("#bdbdbd")
ax.tick_params(colors="#555555", labelsize=8)
ax.legend(loc="upper left", frameon=False, fontsize=8)
fig.tight_layout()
fig.savefig("results/genelleme_egrisi.png")
print("\nyazıldı: results/genelleme_egrisi.txt, results/genelleme_egrisi.png")
