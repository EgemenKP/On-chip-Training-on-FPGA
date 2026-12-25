# training/: CIFAR-10 int8 training (Shao Fig. 9'un karşılığı)

> **Durum:** ✅ Güncel. Donanımın bugünkü aritmetiğiyle (Final Model, D109) sıfırdan 200 epoch int8 VGG16-like: test **%84,99 ± 0,17** (2 seed,
> son 10 epoch ortalaması). Aynı ağın float training'i: Xavier %83,96, He %88,07 (1'er seed). Hepsi yazılım modelinde ölçüldü, FPGA'da değil.
> **Önceki sonuç (27.11):** %73,9, golden/RTL'de olmayan üç ayarla ve ağırlıkta 4 kesir bitiyle alındı (`--goruntu_G`, `--ae round`, `--guncelleme kesir --kesir 4`; aşağıdaki
> bayrak tablosu). **D109 (16–17.12):** 16×16 sistemin golden/RTL'i artık `--g_lms 7 --ae round --alt niti` ile bit-exact (Final Model,
> T %84,99 ± 0,17); bayraksız hâl D109 öncesi aritmetiktir, önceki koşuların komutları anlamını korusun diye varsayılanlar değişmedi.
> Bayraksız `--mod int --ag vgg16like` D109 öncesi donanımın bit-exact modeliydi; onunla VGG16-like 200 epoch'ta test %21,63'te kaldı (06–07.11,
> `--mu 2`, m_u 2 → 1; `RESULTS.md` Fig. 9 bölümü). Aynı int8 aritmetiğiyle NITI'nin kendi ağı vggsmall7 30 epoch'ta %76,45'e ulaştı
> (batch 128); bu ağın max-pool ve FC katmanları RTL'de yok (D39, D101), yani bu sonuç aritmetiğin öğrenebildiğini gösterir, donanımın
> kendisini değil.
> **Ne:** Donanımın bit-exact yazılım modeliyle (`hizli_model.py`) CIFAR-10'da int8 training; teşhis modları (karma) ve
> ölçüm betikleri. Deneylerin hikâyesi: [`docs/README.md`](../docs/README.md).
> **Shao'daki karşılığı:** IV, Fig. 9 (s. 258). **İlgili kararlar:** D87–D89, D101, D102 (ayrıntı: [D102 ekleri](../docs/denetim/2026-11-28-d102-ekleri.md)).

## Dosyalar

| Dosya | Görevi |
|---|---|
| `egit.py` | Training betiği: `--mod int` (tam int8), `--mod float`, `--mod karma` (forward int8, backward/update float) |
| `hizli_model.py` | `golden/system_array/dizi_golden.py`'nin GPU'daki bit-exact kopyası; teşhis bayrakları (`GORUNTU_G`, `GUNCELLEME` vb.) varsayılanda kapalı |
| `karma.py` | Karma mod: forward int8 (bit-exact), backward float32 autograd (STE) |
| `kontrol_hizli.py` | `hizli_model` ↔ dizi golden bit-exact |
| `kontrol_karma.py`, `kontrol_goruntu_int.py`, `kontrol_maxpool_fc.py`, `kontrol_vgg_olcek.py` | Karma mod, görüntü başına G yolu, max-pool/FC ve VGG ölçeği doğruluk testleri |
| [`diagnostics/`](diagnostics/) | Ölçüm ve teşhis betikleri |
| [`tools/`](tools/) | Fig. 9 çizimi, gece run kuyruğu |
| [`results/`](results/) | Run çıktıları. Git'te yalnız belgelerde atıf yapılan 17 run'ın `egri.csv` ve `kaynak.txt`'si (`vgg16like_float200` ve `vgg16like_int`'in `kaynak.txt`'si yok), run dizini ([`results/README.md`](results/README.md)) ve Fig. 9 grafiği ([`results/fig9.png`](results/fig9.png)) |

## `egit.py` bayrakları

"golden/RTL" sütunu: bayrağın varsayılanı golden modelle ve RTL'le bit-exact mı (`kontrol_hizli.py` bayraksız hâli `dizi_golden.py`'ye karşı
doğrular). D109'dan sonra (16–17.12) RTL'in aritmetiği `--g_lms 7 --ae round --alt niti`; `kontrol_hizli.py` iki aritmetiği de sınar.
Teşhis değerleri golden/RTL'in varsayılan yolunda yok (RTL'de hiç yok; `--alt niti` ve `--doyma`'nın karşılığı golden'da `sru_golden.py`'nin
anahtarları olarak duruyor).

**Ağ ve çalıştırma**

| Bayrak | Varsayılan | Ne yapar | golden/RTL |
|---|---|---|---|
| `--ag` | `vgg16like` | ağ: `vgg16like` (D101, 14 katman, tamamen conv), `vgg16like_d87` (eski hâli), `vgg16like_shao`, `vgg16`, `vggsmall7` (NITI'nin ağı) | yalnız `vgg16like` RTL'e eşlenir; diğerleri yalnız yazılımda (max-pool/FC RTL'de yok) |
| `--mod` | `int` | `int`: tam int8 (`hizli_model`); `float`: float32 referansı; `karma`: forward int8, backward ve update float (`karma.py`, teşhis) | `int` = bit-exact |
| `--epoch` | 200 | takvimin uzunluğu (m_u ve öğrenme oranı takvimi buna göre) | — |
| `--dur` | 0 | > 0: takvim `--epoch`'a göre kalır, bu kadar epoch sonra durur (30 epoch'luk teşhis run'ları) | — |
| `--batch`, `--test_batch` | 256, 500 | training ve test batch'i (int'te giriş ölçeği batch başına, D23) | batch = RTL'in BMAX'ı 256 |
| `--tohum` | 1 | seed | — |
| `--mu` | 5 | m_u takviminin başlangıcı (gradyan güncellemesinin bit genişliği; NITI 5 → 4 → 3; D102: VGG16-like için 3 önerilmişti) | m_u RTL'e giriş |
| `--cikti`, `--log`, `--devam` | `results/deneme`, —, kapalı | çıktı klasörü, log dosyası (konsolsuz `pythonw` için), `durum.pt`'den sürdürme | — |
| `--isci` | 2 | veri yükleyici işçisi (her biri ~0,76 GB RAM) | — |
| `--olcum` | 0 | > 0: yalnız bu kadar adımın süresini ölç | — |
| `--saglik_dur` | 2 | int: her epoch `saglik.csv`; art arda bu kadar alarm epoch'u → dur (0: durma) | — |

**Aritmetik (teşhis ve ablasyon); varsayılanlar D109 öncesi donanımdır, bugünkü donanım `--g_lms 7 --ae round --alt niti`**

| Bayrak | Varsayılan (= D109 öncesi golden/RTL) | Teşhis değeri | Ne değiştirir | Git'teki run'larda |
|---|---|---|---|---|
| `--goruntu_G` | kapalı (SRU'nun ortak G'si batch boyunca) | açık | GMS'in ortak G'si görüntü başına | ana sonuç, `f2_t200_tohum2`, K0, K1, K3, K4 |
| `--ae` | `alg1` (Shao Alg. 1, D33) | `round` | a/e yuvarlaması NITI'nin round-to-nearest'i | ana sonuç, `f2_t200_tohum2`, K0–K4, `kopru_*` |
| `--guncelleme` | `shao` (w − g8, ±127; D41) | `kesir`, `sr`, `sr_kesir` | `kesir`: ağırlık `--kesir` kadar ek alt bitle tutulur (ağırlık deposu int8'den geniş); `sr`: stokastik yuvarlamalı güncelleme; `sr_kesir`: g8 gerçek stokastik yuvarlama + kesir | `kesir`: ana sonuç, `f2_t200_tohum2`, K4 |
| `--kesir` | 3 | 4 | `--guncelleme kesir`'in ek bit sayısı | 4: ana sonuç, `f2_t200_tohum2`, K4 |
| `--gms_yok` | kapalı | açık (karma) | SRU'nun ortak G'si yok, her 16'lık grup kendi ölçeğinde | K2 |
| `--bp_int` | kapalı | açık (karma) | karma'da backprop hatası da int8 | K1 |
| `--grup` | 16 (D76) | 0 | SRU grup boyu; 0 = tensör başına tek grup (NITI tarzı) | 0: `kopru_c1_200*` |
| `--doyma` | kapalı (D59) | açık | SRU'da ±127 doyması (D38) | — |
| `--alt` | `shao` (SRU-a1) | `niti` | Alg. 1 satır 6'nın alt yarısı | `kopru_c1_200*`, `kopru_c2d_200` |
| `--grup_g` | -1 (= `--grup`) | 16, 0 | yalnız g (WG) için SRU grup boyu | — (köprü C2c, yerel) |
| `--g_lms` | 0 (= m_u) | 7 | g'nin LMS hedefi; 7: LMS'te 7 bite, m_u'ya GMS'te inilir | `kopru_c2d_200` (Final Model) |
| `--gms_yuv` | `alg1` | `round` | batch G'li int'te GMS aşamasının yuvarlaması | — (köprü C2b′, yerel) |
| `--init` | `xavier` (D88) | `he` | ağırlık başlatma (danışman önerisi, 03.12) | `he_float200` |

Run başına ayarlar: [`results/README.md`](results/README.md).

## Ortam

Run'lar bu bilgisayarda alındı: NVIDIA GeForce RTX 3060 Laptop GPU (CUDA 12.6), PyTorch 2.14 (`+cu126`), Python 3.14; 30.11'de
ölçülen sürümler. Süreler (`egri.csv`'nin `sure_s` sütunundan): tam int8 VGG16-like 200 epoch ≈ 15,3 saat (~275 s/epoch), float32 200
epoch ≈ 2,2 saat (~39 s/epoch), karma 30 epoch ≈ 1–2,3 saat (K0 1,0, K1 1,4, K2 2,3 saat). Veri yükleyici işçisi başına ~0,76 GB RAM (`--isci`).
`--mod int` GPU'da `hizli_model.py` ile çalışır (`dizi_golden.py`'nin bit-exact kopyası); CUDA yoksa CPU'ya düşer (bu durumda süre ölçülmedi).

## Nasıl çalıştırılır
Çalışma dizini `training/`. CIFAR-10 verisi repo'nun bir üstündeki `veri/` klasöründe beklenir (`egit.py` indirmez;
torchvision'ın CIFAR-10 klasör düzeniyle önceden konmalı).

```
python kontrol_hizli.py
python egit.py --mod int --goruntu_G --ae round --guncelleme kesir --mu 5 --kesir 4 --epoch 200 --cikti results/t200 --log results/t200.log
```

İkinci komut %73,9'luk run'ın ayarıdır (görüntü başına G, a/e için round-to-nearest, kesir bitli güncelleme). Bu ayarlar
`hizli_model`'in teşhis bayraklarıdır. Donanımın aritmetiği `--g_lms 7 --ae round --alt niti`'dir (Final Model):
`python egit.py --mod int --g_lms 7 --ae round --alt niti --mu 2 --epoch 200 --cikti results/final`. Bayraksız hâl D109 öncesi aritmetiktir.

## Testler (29.11)
`kontrol_hizli` PASS · `kontrol_karma` 10/10 · `kontrol_goruntu_int` 6/6 · `kontrol_maxpool_fc` PASS · `kontrol_vgg_olcek` PASS.
