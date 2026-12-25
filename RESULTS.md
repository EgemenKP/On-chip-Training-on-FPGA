# Sonuçlar: Shao (ISVLSI 2021) çıktılarının yeniden üretimi

> **Durum (25.12.2026):** Table I 24.12'deki sentezin, Table II 25.12'deki birleşik place & route'un (50 MHz, D115, D116) ölçümleri; raporlar
> [`rtl/system_array/sentez_cikti/`](rtl/system_array/sentez_cikti/). Fig. 9 (bölüm 3): donanımın bugünkü aritmetiğiyle
> (Final Model, D109) sıfırdan 200 epoch int8 VGG16-like test doğruluğu **%84,99 ± 0,17** (2 seed, son 10 epoch ortalaması); **yazılım
> modelinde ölçüldü, FPGA'da değil**. Aynı ağın float'ı Xavier başlatmayla %83,96, He ile %88,07 (1'er seed). RTL testleri 29.11'de
> gerçek bölücü IP'siyle geçti (39/39, D109 öncesi RTL); D115 RTL'iyle bölücüyü kullanan dört test gerçek IP'yle, diğerleri davranışsal modelle geçti. Training deneylerinin
> ayrıntısı: [`docs/README.md`](docs/README.md), run'lar: [`training/results/README.md`](training/results/README.md). Bu belgede geçen eski
> yollar (`final/...`) için `DEVIATIONS.md` sonundaki eşleme tablolarına bakın.

Hedef (Ego, 06.11): Shao'nun kurduğu sistemi birebir gerçekleyip makalenin üç çıktısına (Table I, Table II, Fig. 9) en
yakın sonucu almak; NITI yalnızca Shao'nun sessiz kaldığı yerde hakem. Kararların kaydı: `DEVIATIONS.md` (D1–D116).
Etiketler: `[Ölçüldü]` araçla ölçülen sayı; `[Çıkarım]` makalede yazmayan, bizim yorumumuz; `[Bekliyor]` henüz yok.

## 1. Table I — VC709 (XC7VX690T) kaynak kullanımı

| Kaynak | Shao | Bizim | Not |
|---|---|---|---|
| LUT | 171.248 (%39,5) | 218.489 (%50,4) | `[Ölçüldü]` pe_dizi 92.344 + sistem 126.145. D115 öncesi 333.921 (%77,1) |
| LUTRAM | 24.704 | 1.054 | `[Ölçüldü]` hepsi sistemde; Psum FIFO'ları BRAM'da (D111) |
| FF | 143.565 | 62.890 | `[Ölçüldü]` pe_dizi 35.005 + sistem 27.885 |
| BRAM (36 Kb tile) | 896 | 1.282 (%87,2) | `[Ölçüldü]` sistem 826 (tampon boyu Shao'da yok, Table I'e yakın seçildi, D103, `[Çıkarım]`) + pe_dizi 456 (Psum FIFO'ları, D111) |
| DSP | 2.324 | 2.323 | `[Ölçüldü]` 2304 MAC (D105) + 19 (motor, ön-getirme ve üst modülde adres hesabı) |

- Sentez 24.12, zamanlamaya duyarlı, `flatten none`; iki parça (`pe_dizi` tek başına + `pe_dizi` kara kutulu sistem) toplanır.
  Raporlar: [`rtl/system_array/sentez_cikti/`](rtl/system_array/sentez_cikti/) (`kaynak_*`; blok ayrıntısı `kaynak_hiyerarsi_*`).
- LUT'un inişi: 445.693 (%102,9, D109) → 333.921 (%77,1, D110–D112) → 218.489 (%50,4, D115).
- LUT'un büyük kalemleri: 256 PE 69.376, 16 LMS 60.960, `pe_dizi` çıkış seçimi 22.547, 16 GMS 19.552, ön-getirme 13.716.

## 2. Table II — başarım, güç, verim (Shao 200 MHz; bizim 50 MHz, place & route sonrası)

| | Shao | Bizim | Not |
|---|---|---|---|
| Frekans | 200 MHz | **50 MHz** (20 ns'te bütün kısıtlar tutuyor, WNS +0,010 ns) | `[Ölçüldü]` birleşik place & route + route sonrası optimizasyon, saat ağı dahil, 0 hatalı net, satır bantlı pblock kat planı (D113, D115, D116). D115 öncesi 40 MHz |
| Tepe | — (yazılmamış) | 230,4 GOPS | 2304 MAC × 2 × 50 MHz (200 MHz'de 921,6) |
| Başarım | 771 GOPS | 13,6 GOPS (etkin, VGG16-like, batch 256) | `[Çıkarım]` D108'in çevrim modeli (RTL'e komut komut eşit `[Ölçüldü]`) × 50 MHz; 200 MHz'de 54,4 |
| Güç | 16,27 W | 5,53 W | `[Ölçüldü]` route sonrası vektörsüz `report_power` @ 50 MHz (güven "Medium", bağlamsız, I/O yok): dinamik 5,06 + statik 0,47 |
| Verim | 47,38 GOPS/W | 2,46 GOPS/W (tepe ile 41,6) | etkin GOPS / güç |

- 50 MHz'i sınırlayan yollar (route sonrası): en uzun yol CLU'da, 19,97 ns: `u_fe/a_r` → EPU → max_tree → toplayıcı → bölücü girişi, 69 seviye,
  %66'sı tel. CLU dışındaki en uzun yol 19,74 ns ve %96'sı tel: FSM'in komut register'ı → veri tamponunun adresi.
  Yani yalnız CLU'ya pipeline koymak yetmez, çipe yayılan kontrol sinyalleri de hemen arkada. RTL değişikliği ister; yapılmadı.
- Pay çok ince: +0,010 ns. Analizde kart üstü saat üretecinin jitter'ı yok ve tasarım FPGA'da çalıştırılmadı; 48 MHz'de pay 0,79 ns (D116).
- Kaynak raporlar: `rtl/system_array/sentez_cikti/*_birlesik_kat20_route.txt` (zamanlama, güç, kaynak, route durumu). Betik
  `rtl/system_array/yerlesim.tcl`. D115 öncesinin 25 ns ve 5 ns koşuları `*_kat25_*` ve `*_kat_*` (saat ağı gecikmesiz sayılmış, D116).
- Güç gerçek anahtarlama verisi olmadan (SAIF yok). Shao ölçüm mü tahmin mi yazmıyor. Shao'nun güç ve GOPS'u 200 MHz'de, bizimki
  50 MHz'de; aynı frekansta kıyas değil.
- Shao GOPS'un hesabını yazmıyor; 771, bizim tepe tanımımızın %83,7'si `[Çıkarım]`.
- Harici bellek modellenmedi (veri çip üstünde varsayıldı).

### 2.1 Shao ile fark: nerede, ne kadar, neden

| | Shao | Bizim | Fark |
|---|---|---|---|
| Etkin başarım | 771 GOPS | 13,6 GOPS | **57 kat geride** |
| Verim | 47,38 GOPS/W | 2,46 GOPS/W | **19 kat geride** |
| Frekans | 200 MHz | 50 MHz | 4 kat geride |
| LUT / BRAM | 171.248 / 896 | 218.489 / 1.282 | 1,28 / 1,43 kat fazla |
| DSP | 2.324 | 2.323 | aynı |
| CIFAR-10 doğruluğu | ~%88 (şekilden) | %84,99 ± 0,17 (Final Model, 2 seed, yazılım modeli) | ~3 puan geride |

Aynı sayıda MAC var; fark dizinin büyüklüğünden değil, ne kadar hızlı ve ne kadar dolu çalıştığından geliyor. 57 kat dört çarpana ayrılıyor
`[Çıkarım]` (`gops_modeli.py`'nin tavanlarından):

| Çarpan | Kat | Neden | Shao'da |
|---|---|---|---|
| Saat | 4 | CLU'da pipeline yok; kontrol sinyalleri çip boyunca tek çevrimde gidiyor | 200 MHz; CLU için "multi-stage pipelines" (s. 5) |
| Boş PE satırları | 2,59 | 4×4 ve 2×2 haritalar 16 satırı doldurmuyor; satırlara yalnız harita satırı açılıyor (D72) | "along the batch or row dimensions" (III-D) |
| Yükleme ve komut başı/sonu | 4,49 | komutlar sırayla, yükleme hesapla örtüşmüyor (D50) | yazmıyor |
| Kalan | 1,22 | açıklanamıyor; Shao GOPS'un hesabını vermiyor | yazmıyor |

- Çarpanlar sırayla uygulanır (54,4 → 141,0 → 633,5 → 771 GOPS @ 200 MHz); tek tek alındıklarında kazançları farklıdır. 633,5 bir
  tavandır: yükleme ve komut maliyetinin sıfır olduğu durum gerçekte olmaz.
- Verimdeki 19 kat, güçten değil başarımdan geliyor: güç Shao'nunkinin üçte biri, etkin GOPS elli yedide biri. Dizi tam dolu çalışsaydı,
  aynı güç tahminiyle 41,6 GOPS/W olurdu.
- LUT farkının (47.241) hangi bloktan geldiği bilinemiyor: Shao blok başına kaynak vermiyor. LUTRAM + BRAM birlikte bakıldığında Shao
  Psum FIFO'larını LUTRAM'da tutuyor olabilir (24.704 LUTRAM) `[Çıkarım]`; bizimki BRAM'da (456 tile, D111). BRAM fazlası (386) bundan küçük.

## 3. Fig. 9 — CIFAR-10 top-1 test hatası

**Güncel (09.12, Final Model):** donanımın bugünkü aritmetiği (D109), sıfırdan 200 epoch, yazılım modelinde
(`training/results/kopru_c2d_200`, `kopru_c2d_200_t2`). Test hatası `[Ölçüldü]`:

| | 30. epoch | 200. epoch | Son 10 epoch ort. | Seed |
|---|---|---|---|---|
| Shao (şekilden, yaklaşık) | ~%20 | ~%12 | — | — |
| **VGG16-like int8, Final Model** | %26,9 / %29,6 | %14,4 / %15,4 | **%15,0** (doğruluk %84,99 ± 0,17) | 2 |
| VGG16-like float32, Xavier (int8'le aynı başlatma) | %27,8 | %16,1 | %16,0 (doğruluk %83,96) | 1 |
| VGG16-like float32, He | %18,8 | %12,0 | %11,9 (doğruluk %88,07) | 1 |

- ± 0,17, iki seed'in yarı farkıdır. Yapılandırma test doğruluğuna bakılarak seçildi; ayrı doğrulama (validation) kümesi yok.
- Int8, Xavier'li float düzeyinde ama He'li float'ın ~3 puan altında; "float32'ye eşit" denemez.
- Aşağıdaki grafik bu sonucu içermiyor; 29.11'deki teşhis ayarlı run'ı gösteriyor.

**Önceki sonuç (29.11):** öğrenme etabından (22–26.11) sonra, düzeltilmiş kodla sıfırdan 200 epoch (`training/results/t200_sifirdan_mu5_k4`):

| | Shao (şekilden okunmuş, yaklaşık) | Bizim, 29.11 |
|---|---|---|
| VGG16-like int8 (teşhis ayarlarıyla), 30. epoch | ~%20 | %36,5 (test doğruluğu %63,48) `[Ölçüldü]` |
| VGG16-like int8 (teşhis ayarlarıyla), 200. epoch | ~%12 | **%26,1** (test doğruluğu %73,88; en iyi %74,6, 157. epoch) `[Ölçüldü]` |
| VGG16-like float32 (Xavier), 200. epoch | — | %16,1 (test doğruluğu %83,9) `[Ölçüldü]` |

Bu int8 sonucu `hizli_model`'in teşhis bayraklarıyla alındı (görüntü başına G, a/e için round-to-nearest, m_u 5 → 4 → 3 ile
kesir 4); golden/RTL bu ayarları içermiyor.

![Fig. 9 karşılığı: epoch'a göre test hatası; VGG16-like int8 (teşhis ayarları: görüntü başına G, a/e round, kesir 4) ve float32](training/results/fig9.png)

Grafik `training/tools/fig9_ciz.py` ile git'teki `egri.csv`'lerden üretildi (int8: son %26,12, en düşük %25,40; float32: son %16,09,
en düşük %15,90). Shao'nun eğrisi çizilmedi: verisi yok; şekilden okunan değeri ~%12 (200. epoch). Run'ların dizini ve ayarları:
[`training/results/README.md`](training/results/README.md).

Aşağıdaki tablo 06–07.11'deki ilk durumdur (tarihsel; bayraksız, yani donanımın bit-exact modeliyle).

**İlk durum (06–07.11):**

| | Shao (şekilden okunmuş, yaklaşık) | Bizim |
|---|---|---|
| VGG16-like, 30. epoch | ~%20 | %77,1 (test doğruluğu %22,92) `[Ölçüldü]` |
| VGG16-like, 200. epoch | ~%12 | %78,4 (test doğruluğu %21,63; 30. epoch'tan beri %20–25 bandında, m_u 2 → 1) `[Ölçüldü]` |
| VGG16 (max-pool'lu), 200. epoch | ~%12–13 | koşulmadı (Ego kararı, 06.11: yalnızca kıyas eğrisi, D102'deki ezberleme testinde aynı derinlikte o da öğrenmedi) |

- Aritmetik çerçeve (hizli_model = golden = RTL, bit bit) NITI'nin kendi ağında doğrulandı: vggsmall7, 30 epoch test
  %76,45 (eşik %70; NITI'nin 200 epoch sonucu %90,7) `[Ölçüldü]`.
- Teşhis koşusu (07.11): aynı VGG16-like, aynı başlatma (Xavier) ve veri, **float32** (SGD 0.01, momentum 0.9,
  lr 15. ve 22. epoch'ta ×0,1), 30 epoch: test doğruluğu **%64,10** (ilk 4 epoch şans düzeyinde, 5. epoch'ta kalkıyor)
  `[Ölçüldü]`; aynı noktada int %22,92. Yani ağ eğitilebilir; tıkanma int8 eğitiminde (bu derinlikte NITI/Shao
  aritmetiği + bizim m_u takvimi). Hangi parçası olduğu ayrıştırılmadı `[Çıkarım]`. Shao'nun bu ağı nasıl eğittiği
  (m_u takvimi, başlatma, öğrenme ayarları) metinde yok. Float eğrisi: `training/results/vgg16like_float30/` (yerel; repo'da yok).
- Ağın sonu: son max-pool + FC yerine tek s2 conv; 2×2 girişte tek bir FC'ye denk (D101). Bizim tercihimiz, Shao ağın sonunu yazmıyor.

## 4. Bilinen sınırlamalar
1. Place & route satır bantlı pblock kat planıyla kapanıyor (D113). D115'ten önce pblock'suz route level 7 ile düşüyordu (D112); D115
   RTL'iyle pblock'suz denenmedi. Table I sentez sonrası (LUT %50,4), route sonrası LUT 202.529 (%46,8).
2. 200 MHz tutmuyor: place & route sonrası 50 MHz (20 ns'te WNS +0,010 ns, D116). En uzun yol CLU → bölücü; kontrol sinyallerinin uzun
   telleri hemen arkada (bölüm 2). Yükseltmek RTL değişikliği ister; yapılmadı.
3. Pooling birimi yok (D39); ağın sonu s2 conv (D101). VGG16 (max-pool'lu) referansı yalnızca yazılımda (hizli_model'in maxpool/FC yolu).
4. Harici bellek / DDR yok; VGG16-like bu çipte çalışmaz: ağırlıklar tamponun 12,5 katı, veri batch 256'da 117, batch 1'de 7,5 katı
   `[Ölçüldü (hesap)]`. FSM'de adım ortasında yeniden doldurma yok. 13,6 GOPS bütün veri çipteymiş gibi hesaplandı, bu yüzden iyimser (D103, D108).
5. Komutlar sırayla, yükleme ile hesap örtüşmüyor (D50) → etkin GOPS düşük (D108).
6. Fig. 9'un karşılığı Final Model'dir (%84,99 ± 0,17, 2 seed, D109); sayı bit-exact yazılım modelinden, FPGA'dan değil. Table I/II aynı
   aritmetikli RTL'in ölçümüdür. Eski %73,9 golden/RTL'de olmayan ayarlarla, %21,63 D109 öncesi donanım aritmetiğiyle alındı.
7. Açık sorular: WG'nin dizide açılımı (D73); CLU'nun son >>4'ü Shao'da çizilmemiş (D5).
8. RTL'in bit-exact doğruluğu test ağlarında (ag1–ag6, ag9; en çok 48 kanal, batch 4) gösterildi; VGG16-like ölçeği yalnız `hizli_model` ↔
   golden karşılaştırmasıyla sınandı; 13,6 GOPS (50 MHz; 200 MHz'de 54,4) çevrim modelinin tahmini (D103, D108, D115). Ayarlar ve run'lar: [`training/README.md`](training/README.md).

**Kapananlar:** gerçek bölücü IP'siyle sistem koşusu (Ego, 07.11, `dizi/run_sim.tcl`, altı test PASS; 29.11'de bütün RTL testleri,
39/39, gerçek IP'yle yeniden geçti; 25.12'de D115 RTL'iyle bölücüyü kullanan dört test yine geçti).

## 5. Kaynak ayrımı: makale, bizim çıkarımımız, Claude
- **Ego'nun işi / bizzat doğrulanabilir:** PE ve SRU modülleri (Egemen'in testleri), Vivado'daki run_sim koşuları,
  makale okuması (Fig. 2, 3–6, 8, Table I/II).
- **Claude'dan gelen (sunmadan önce Ego'nun kontrol etmesi gereken):** D72–D116 kararlarının çoğu (dizi eşlemesi, tampon düzeni,
  donanımlaştırma, D101/D102 eğitim kararları), GOPS modeli (D108) ve "771 = tepenin %83,7'si" yorumu, Shao farkının dökümü (§2.1), Fig. 9
  farkının yorumu. Danışmana sunarken bunların hangisinin makaleden, hangisinin bizim çıkarımımız olduğu ayrıca belirtilmeli (`DEVIATIONS.md`'deki kanıt etiketleri).
