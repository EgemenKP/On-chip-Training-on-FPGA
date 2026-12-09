# Parametre tablosu: Shao, NITI ve bizim üç yapılandırmamız (08.12.2026)

> **Durum:** ⚠️ Taslak. "Bizde" sütunları koddan ve `egri.csv`'lerden doğrulandı; satır numaraları 09.12 commit'ine göre. Shao ve NITI sütunlarında yalnız
> kaynağın yeri var; değerleri Ego makaleden okuyup dolduracak (danışman kuralı).
> **Soru (danışman):** VGG, katman, nöron, aktivasyon, batch norm, epoch, batch size, regularization, weight init
> Shao'da, NITI'de ve bizde ne? Testler hangi py dosyalarıyla yapıldı?
> **Hazırlayan:** Claude (tablo, kod satırları, sayfa eşlemesi). Makale değerleri Ego'nun okumasından gelecek.

## Bizim üç yapılandırmamız

Üçü de aynı ağ (VGG16-like, 14 katman) ve aynı eğitim betiği (`training/egit.py --mod int --ag vgg16like`). Farkları
yalnız aritmetik bayraklarında.

| | RTL bit-exact | t200 (ana sonuç) | C2d-200 (köprü) |
|---|---|---|---|
| Ne | Donanımın birebir modeli: bayraksız `hizli_model.py` = golden = RTL | RTL'de olmayan 3 ayarla en iyi tam int8 sonucumuz | Shao'dan en az sapmayla öğrenen yapılandırma arayışı (köprü deneyi) |
| Komut | `--mod int --mu 2 --epoch 200` | `--mod int --goruntu_G --ae round --guncelleme kesir --kesir 4 --mu 5 --epoch 200` | `--mod int --grup 16 --g_lms 7 --ae round --alt niti --guncelleme shao --mu 2 --epoch 200` |
| Koşu klasörü (`training/results/`) | `vgg16like_int` (06–07.11) | `t200_sifirdan_mu5_k4` (26–27.11), `t200_tohum2` | `kopru_c2d_200` (08.12), `kopru_c2d_200_t2` (sürüyor) |
| **Test, T = son 10 epoch ort.** | **%20,70** (son epoch %21,63) | **%74,07 / %74,50** (2 tohum) | **%85,16** (tek tohum, [Geçici]) |
| Eğitim, son 10 epoch ort. | %22,26 | %97,37 / %97,64 | %96,71 |
| Golden/RTL'de var mı | Evet (tanım gereği) | Hayır: görüntü başına G, a/e RTN, ağırlıkta 4 kesir biti | Hayır: g LMS 7, a/e RTN, Alg. 1 satır 6 NITI alt yarısı |

Referanslar (aynı ağ, aynı betik): float32 `vgg16like_float200` T %83,96 (tek tohum); NITI modu `kopru_c1_200`
(`--grup 0 --ae round --alt niti --guncelleme shao --mu 2`) T %84,17 / %84,45. Aynı ağın float'ı ile int8
yapılandırmalarının T'si yan yana konursa: 83,96 (float) · 84,31 (C1, 2 tohum) · 85,16 (C2d, 1 tohum) · 74,3 (t200) · 20,7 (bit-exact).

## Danışmanın listesi

Sayfalar "PDF sayfası (basılı sayfa)". Shao PDF n = basılı 253 + n; NITI (IEEE TPDS 33(11), 2022) PDF n = basılı 3248 + n.

| Parametre | Shao (yer → Ego doldurur) | NITI (yer → Ego doldurur) | Bizde (üç yapılandırmada aynı) | Kodda |
|---|---|---|---|---|
| **VGG** | IV. bölüm, PDF 5 (s. 258): VGG16-like tanım kuralı. Katman listesi yok. Fig. 9, PDF 6 | Table 5, PDF 8: VGG-small-7/8/9. Kod: `ti_vgg.py` | VGG16-like: VGG16'ya Shao'nun "max-pool + ardındaki s1 conv → s2 conv" kuralı uygulandı; son max-pool + FC de tek s2 conv (D87, D101) | `egit.py:37–70` |
| **Katman** | Vermiyor | Table 5 | 14 katman, hepsi 3×3 conv, padding 1; 5'i stride 2 (3., 5., 8., 11., 14. katman), FC ve max-pool yok | `egit.py:37–70` |
| **Nöron** (kanal) | Vermiyor | Table 5 | Kanallar: 64, 64, 128/s2, 128, 256/s2, 256, 256, 512/s2, 512, 512, 512/s2, 512, 512, 10/s2. 14,76 M ağırlık, bias yok; bir görüntü için 276 490 çıkış nöronu (aktivasyon) | `egit.py:37–70, 137` |
| **Aktivasyon** | Fig. 8 metni, PDF 5: function engine'de ReLU birimi | Fig. 1, PDF 5 | ReLU, ilk 13 katmanın çıkışında; son katmanda yok | `hizli_model.py:12, 226` |
| **Batch norm** | Metinde yok | PDF 9: BN yalnız AlexNet fp32 kıyas ayarında anılıyor; VGG-small için ayrıca bak | Yok (int8 donanımda BN birimi yok) | — |
| **Epoch** | Metinde yok; Fig. 9'un yatay ekseni, PDF 6 | §4.3, PDF 8: epoch sayısı ve m_u takvimi | 200 | `egit.py:275` (m_u takvimi: 170) |
| **Batch size** | Metinde yok | PDF 10: CIFAR-10 eğitim batch'i | 256 (test 500); RTL'in BMAX'ı 256 | `egit.py:276` |
| **Regularization** | Metinde yok; donanımda dropout birimi yok (Fig. 8) | VGG-small'da dropout (kod: `ti_torch.py:439–455`); weight decay için PDF 9 | Dropout yok, weight decay yok; yalnız veri çoğaltma (4 piksel dolgulu rastgele kırpma + yatay çevirme + normalizasyon) | `egit.py:160` |
| **Weight init** | Metinde yok | Table 3, PDF 7–8: uniform ve normal karşılaştırması | Xavier-uniform, sonra int8'e `weight_quant` (round(W / max\|W\| · 127)) (D88) | `egit.py:77–98` |
| (w int8) | II. bölüm, PDF 2: int8 ağırlık | §3, PDF 4 | int8; t200'de ağırlık deposu int8 + 4 kesir biti | `hizli_model.py` |

## Üç yapılandırmayı ayıran aritmetik

| Ayar | Shao | NITI | RTL bit-exact | t200 | C2d-200 |
|---|---|---|---|---|---|
| SRU grubu (LMS) | 16'lık gruplar, III-B, PDF 4 | Yok (tensör başına) | 16 | 16 | 16 |
| Ortak üs G (GMS) | III-B, PDF 4 ("whole layer outputs") | Tensör başına | Batch boyunca ortak | **Görüntü başına** | Batch boyunca ortak |
| g'nin LMS hedefi | — | — | m_u (tek hedef) | m_u | **7**, m_u'ya GMS'te inilir |
| a/e yuvarlaması | Alg. 1, PDF 3 | Deneylerde RTN, PDF 8 | Alg. 1 | **RTN** | **RTN** |
| Alg. 1 satır 6 alt yarısı | `f[bp/2, 0]`, PDF 3 | `f[bp/2 − 1, 0]`, Alg. 3 | Shao | Shao | **NITI** |
| Weight update | function engine, Fig. 8 | `w − g`, PDF 6 | `w − g8`, ±127 | **kesir 4** (ağırlıkta 4 ek bit) | `w − g8`, ±127 |
| m_u takvimi (ep 1–100 / 101–150 / 151–200) | Yazmıyor | 5 / 4 / 3, PDF 8 | 2 / 1 / 1 | 5 / 4 / 3 | 2 / 1 / 1 |

Ayrıntı ve tez/kod karşılaştırması: [kaynak denetimi](2026-11-24-kaynak-denetimi.md) (satır 1–19). Kararlar: DEVIATIONS
D33, D41, D76, D87, D88, D101, D102. Köprü deneyinin kuralları ve sonuçları: [köprü planı](../plans/2026-12-04-kopru-fark-tablosu.md).

## Py dosyaları

| Dosya | Görevi |
|---|---|
| `training/egit.py` | Eğitim betiği. `--mod int` tam int8, `--mod float` float32 referansı, `--mod karma` teşhis. Bütün bayraklar [training/README.md](../../training/README.md) |
| `training/hizli_model.py` | `golden/system_array/dizi_golden.py`'nin GPU'daki bit-exact kopyası; teşhis bayrakları varsayılanda kapalı |
| `training/kontrol_hizli.py` | `hizli_model` ↔ dizi golden bit-exact testi |
| `training/kontrol_goruntu_int.py` | Görüntü başına G yolunun her görüntüde standart yolla bit-exact olduğu testi (t200'ün yolu) |
| `training/diagnostics/` | Ölçüm ve teşhis betikleri ([README](../../training/diagnostics/README.md)) |
| `training/results/` | Koşu çıktıları (`egri.csv`, `kaynak.txt`); koşu dizini [results/README.md](../../training/results/README.md) |
