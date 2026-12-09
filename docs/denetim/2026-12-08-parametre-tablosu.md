# Parametre karşılaştırma tablosu: Shao et al., NITI ve uygulanan yapılandırmalar (08.12.2026)

> **Durum:** ⚠️ Taslak. Uygulama sütunları kaynak koddan ve `egri.csv` dosyalarından doğrulanmıştır; satır numaraları 09.12 commit'ine
> aittir. Shao et al. ve NITI sütunlarında yalnızca ilgili bilginin kaynaktaki yeri verilmiştir; değerler yazar tarafından
> makalelerden okunarak doldurulacaktır (danışman kuralı).
> **Kapsam (danışman sorusu):** Ağ mimarisi, katman sayısı, kanal sayıları, aktivasyon, batch norm, epoch, batch size,
> regularization ve weight init parametrelerinin Shao et al., NITI ve bu çalışmadaki karşılıkları; testlerde kullanılan Python dosyaları.
> **Hazırlayan:** Claude (tablo yapısı, kod satır numaraları, sayfa eşlemesi). Makale değerleri yazarın kendi okumasından gelecektir.

## Değerlendirilen yapılandırmalar

Üç yapılandırma da aynı ağı (VGG16-like, 14 katman) ve aynı eğitim betiğini (`training/egit.py --mod int --ag vgg16like`)
kullanmaktadır. Yapılandırmalar yalnızca aritmetik parametreleri bakımından farklılık gösterir.

| | RTL bit-exact | t200 | Final Model (C2d-200) |
|---|---|---|---|
| Tanım | Donanımın bit düzeyinde birebir modeli: parametresiz `hizli_model.py` ≡ golden ≡ RTL | RTL'de bulunmayan üç ayar ile elde edilen en yüksek tam int8 sonucu | Shao mimarisinden en az sapma ile öğrenmeyi sağlayan yapılandırma (köprü deneyi) |
| Komut satırı parametreleri | `--mod int --mu 2 --epoch 200` | `--mod int --goruntu_G --ae round --guncelleme kesir --kesir 4 --mu 5 --epoch 200` | `--mod int --grup 16 --g_lms 7 --ae round --alt niti --guncelleme shao --mu 2 --epoch 200` |
| Sonuç klasörü (`training/results/`) | `vgg16like_int` (06–07.11) | `t200_sifirdan_mu5_k4` (26–27.11), `t200_tohum2` | `kopru_c2d_200` (08.12), `kopru_c2d_200_t2` (09.12) |
| **Test doğruluğu, T = son 10 epoch ortalaması** | **%20,70** (son epoch %21,63) | **%74,07 / %74,50** (2 seed) | **%85,16 / %84,81** (2 seed, [Kesin]) |
| Eğitim doğruluğu, son 10 epoch ortalaması | %22,26 | %97,37 / %97,64 | %96,71 / %95,65 |
| Golden model / RTL karşılığı | Mevcut (tanım gereği) | Mevcut değil (görüntü başına G, a/e için RTN, ağırlıkta 4 kesir biti) | Mevcut değil (g için LMS 7, a/e için RTN, Alg. 1 satır 6'da NITI alt yarı sınırı) |

Referans değerler (aynı ağ, aynı betik): float32 `vgg16like_float200` için T %83,96 (tek seed); NITI modu `kopru_c1_200`
(`--grup 0 --ae round --alt niti --guncelleme shao --mu 2`) için T %84,17 / %84,45. Karşılaştırmalı T değerleri:
83,96 (float32) · 84,31 (C1, 2 seed ortalaması) · 84,99 (C2d, 2 seed ortalaması) · 74,3 (t200) · 20,7 (RTL bit-exact).

## Ağ ve eğitim parametreleri

Sayfa atıfları PDF sayfa numarasıdır (parantez içinde basılı sayfa). Shao et al.: PDF n = basılı 253 + n; NITI (IEEE TPDS 33(11), 2022): PDF n = basılı 3248 + n.

| Parametre | Shao et al. (kaynak) | NITI (kaynak) | Uygulama (üç yapılandırmada ortak) | Kod konumu |
|---|---|---|---|---|
| **Ağ mimarisi** | Bölüm IV, PDF s. 5 (s. 258): VGG16-like dönüşüm kuralı; katman listesi verilmemiştir. Fig. 9, PDF s. 6 | Table 5, PDF s. 8: VGG-small-7/8/9. Kaynak kod: `ti_vgg.py` | VGG16 üzerine Shao dönüşüm kuralı uygulanmıştır (max-pool + ardından gelen stride 1 conv → stride 2 conv); son max-pool ve FC katmanı da tek bir stride 2 conv ile değiştirilmiştir (D87, D101) | `egit.py:37–70` |
| **Katman sayısı** | Belirtilmemiş | Table 5 | 14 katman; tümü 3×3 conv, padding 1; beşi stride 2 (3., 5., 8., 11. ve 14. katman); FC ve max-pool katmanı bulunmamaktadır | `egit.py:37–70` |
| **Kanal sayıları** | Belirtilmemiş | Table 5 | 64, 64, 128/s2, 128, 256/s2, 256, 256, 512/s2, 512, 512, 512/s2, 512, 512, 10/s2. Toplam 14,76 M ağırlık, bias kullanılmamaktadır; bir görüntü için 276 490 çıkış nöronu (aktivasyon) | `egit.py:37–70, 137` |
| **Aktivasyon** | Fig. 8 açıklaması, PDF s. 5: function engine içindeki ReLU birimi | Fig. 1, PDF s. 5 | İlk 13 katmanın çıkışında ReLU; son katmanda aktivasyon uygulanmamaktadır | `hizli_model.py:12, 226` |
| **Batch norm** | Belirtilmemiş | PDF s. 9: BN yalnızca AlexNet fp32 karşılaştırma ayarında anılmaktadır; VGG-small için ayrıca incelenmelidir | Kullanılmamaktadır (int8 donanımda BN birimi bulunmamaktadır) | — |
| **Epoch** | Metinde belirtilmemiş; Fig. 9 yatay ekseni, PDF s. 6 | Bölüm 4.3, PDF s. 8: epoch sayısı ve m_u takvimi | 200 | `egit.py:275` (m_u takvimi: 170) |
| **Batch size** | Belirtilmemiş | PDF s. 10: CIFAR-10 eğitim batch boyutu | 256 (test için 500); RTL'deki BMAX parametresi 256'dır | `egit.py:276` |
| **Regularization** | Metinde belirtilmemiş; donanımda dropout birimi bulunmamaktadır (Fig. 8) | VGG-small'da dropout (kaynak kod: `ti_torch.py:439–455`); weight decay için PDF s. 9 | Dropout ve weight decay kullanılmamaktadır; yalnızca veri artırma uygulanmaktadır (4 piksel dolgu ile rastgele kırpma, yatay çevirme, normalizasyon) | `egit.py:160` |
| **Weight init** | Belirtilmemiş | Table 3, PDF s. 7–8: uniform ve normal başlatma karşılaştırması | Xavier-uniform başlatma, ardından `weight_quant` ile int8'e dönüşüm: round(W / max\|W\| · 127) (D88) | `egit.py:77–98` |
| **Ağırlık hassasiyeti** | Bölüm II, PDF s. 2: int8 ağırlık | Bölüm 3, PDF s. 4 | int8; t200 yapılandırmasında ağırlık deposu int8 + 4 kesir biti | `hizli_model.py` |

## Yapılandırmalar arasındaki aritmetik farklar

| Parametre | Shao et al. | NITI | RTL bit-exact | t200 | Final Model |
|---|---|---|---|---|---|
| SRU grup boyutu (LMS) | 16 elemanlı gruplar, Bölüm III-B, PDF s. 4 | Grup yok (tensör düzeyinde) | 16 | 16 | 16 |
| Ortak üs G (GMS) | Bölüm III-B, PDF s. 4 ("whole layer outputs") | Tensör düzeyinde | Batch düzeyinde | **Görüntü başına** | Batch düzeyinde |
| g için LMS hedefi | — | — | m_u (tek hedef) | m_u | **7** (m_u'ya indirgeme GMS aşamasında) |
| a/e yuvarlama yöntemi | Alg. 1, PDF s. 3 | Deneylerde RTN, PDF s. 8 | Alg. 1 | **RTN** | **RTN** |
| Alg. 1 satır 6, alt yarı sınırı | `f[bp/2, 0]`, PDF s. 3 | `f[bp/2 − 1, 0]`, Alg. 3 | Shao | Shao | **NITI** |
| Weight update | Function engine, Fig. 8 | `w − g`, PDF s. 6 | `w − g8`, ±127 | **4 kesir biti ile** (ağırlıkta 4 ek bit) | `w − g8`, ±127 |
| m_u takvimi (epoch 1–100 / 101–150 / 151–200) | Belirtilmemiş | 5 / 4 / 3, PDF s. 8 | 2 / 1 / 1 | 5 / 4 / 3 | 2 / 1 / 1 |

Ayrıntılı tez ve kod karşılaştırması: [kaynak denetimi](2026-11-24-kaynak-denetimi.md) (satır 1–19). İlgili kararlar: DEVIATIONS
D33, D41, D76, D87, D88, D101, D102. Köprü deneyinin kuralları ve sonuçları: [köprü planı](../plans/2026-12-04-kopru-fark-tablosu.md).

## Python dosyaları

| Dosya | İşlev |
|---|---|
| `training/egit.py` | Eğitim betiği: `--mod int` tam int8 eğitim, `--mod float` float32 referans eğitimi, `--mod karma` teşhis amaçlı karma mod. Tüm parametreler: [training/README.md](../../training/README.md) |
| `training/hizli_model.py` | `golden/system_array/dizi_golden.py` modelinin GPU üzerindeki bit-exact karşılığı; teşhis bayrakları varsayılan olarak kapalıdır |
| `training/kontrol_hizli.py` | `hizli_model` ile dizi golden modeli arasındaki bit-exact doğrulama testi |
| `training/kontrol_goruntu_int.py` | Görüntü başına G yolunun her görüntüde standart yol ile bit-exact eşdeğerliğini doğrulayan test (t200 yolu) |
| `training/diagnostics/` | Ölçüm ve teşhis betikleri ([README](../../training/diagnostics/README.md)) |
| `training/results/` | Koşu çıktıları (`egri.csv`, `kaynak.txt`); koşu dizini: [results/README.md](../../training/results/README.md) |
