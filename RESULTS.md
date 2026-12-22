# Sonuçlar: Shao (ISVLSI 2021) çıktılarının yeniden üretimi

> **Durum (18.12.2026):** Table I 17.12'deki son sentezin, Table II 18.12'deki birleşik place & route'un (40 MHz, D113) ölçümleri; raporlar
> [`rtl/system_array/sentez_cikti/`](rtl/system_array/sentez_cikti/). Fig. 9 (bölüm 3) 25–29.11'deki training run'ları: sıfırdan 200
> epoch int8 VGG16-like test hatası %26,1 (doğruluk %73,9), **yazılım modelindeki üç teşhis ayarıyla ve m_u 5 → 4 → 3 takvimiyle**;
> donanımın bit-exact modeliyle (m_u 2 → 1) %78,4 hata (doğruluk %21,63). RTL testlerinin hepsi 29.11'de Vivado'da gerçek bölücü IP'siyle geçti (39/39). Training deneylerinin
> ayrıntısı: [`docs/README.md`](docs/README.md), run'lar: [`training/results/README.md`](training/results/README.md). Bu belgede geçen eski
> yollar (`final/...`) için `DEVIATIONS.md` sonundaki eşleme tablolarına bakın.

Hedef (Ego, 06.11): Shao'nun kurduğu sistemi birebir gerçekleyip makalenin üç çıktısına (Table I, Table II, Fig. 9) en
yakın sonucu almak; NITI yalnızca Shao'nun sessiz kaldığı yerde hakem. Kararların kaydı: `DEVIATIONS.md` (D1–D113).
Etiketler: `[Ölçüldü]` araçla ölçülen sayı; `[Çıkarım]` makalede yazmayan, bizim yorumumuz; `[Bekliyor]` henüz yok.

## 1. Table I — VC709 (XC7VX690T) kaynak kullanımı

| Kaynak | Shao | Bizim | Not |
|---|---|---|---|
| LUT | 171.248 (%39,5) | 333.921 (%77,1) | `[Ölçüldü]` zamanlamaya duyarlı sentez, `flatten none`, D107, D109–D112 dahil: pe_dizi 147.315 + sistem 186.606 (17.12). D112 öncesi: 342.385 (%79,0; 98.465 + 243.920). D110/D111 öncesi: 445.693 (%102,9; pe_dizi 148.214 + sistem 297.479). D109 öncesi (07.11): sistem 288.126, toplam 436.340 (%100,7); hızlı sentezde 274.397, toplam 422.611 (%97,6) |
| LUTRAM | 24.704 | 1.142 | `[Ölçüldü]` sistem 1.142; pe_dizi 0 (Psum FIFO'ları BRAM'da, D111; önce 44.032) |
| FF | 143.565 | 63.160 | `[Ölçüldü]` pe_dizi 35.025 + sistem 28.135 (D112 öncesi 63.157, D111 öncesi 68.368) |
| BRAM (36 Kb tile) | 896 | 1.280 (%87,1) | `[Ölçüldü]` sistem 824 (816 RAMB36 + 16 RAMB18; tampon boyu Shao'da yok, Table I'e yakın seçildi, D103, `[Çıkarım]`) + pe_dizi 456 (Psum FIFO'ları, 448 RAMB36 + 16 RAMB18, D111) |
| DSP | 2.324 | 2.354 | `[Ölçüldü]` 2304 MAC (D105, DSP48E1'de) + 50 (SRU/CLU) |

- Kaynak raporlar: [`rtl/system_array/sentez_cikti/`](rtl/system_array/sentez_cikti/) (`kaynak_dizi_sentez.txt` + `kaynak_sistem_sentez.txt`; blok
  ayrıntısı `kaynak_hiyerarsi_*`). İki parçalı sentez: `pe_dizi` tek başına + sistem (`pe_dizi` kara kutu); toplam = toplam.
- Sentez sonrası rapor. LUT %77,1 (D110 GMS daraltma −53.559, D111 Psum FIFO → BRAM −49.749, D112 seçimin pe_dizi'ye taşınması −8.464; önce %102,9): tasarım sentezde VC709'a sığıyor; yerleştirme için hedef ~%85'ti. Birleşik place & route: pblock'suz route global congestion level 7 ile düşüyordu (17.12, D112); satır bantlı pblock kat planıyla route tamam, 25 ns'te zamanlama tutuyor (18.12, D113; route sonrası LUT 300.493). BRAM %87,1'e çıktı; LUT'u kurtarırken BRAM satırında Shao'dan uzaklaşıldı.
- LUT farkının büyük kalemleri (D103–D106 ölçümü, 06.11 hızlı sentez): 16 LMS ≈ 97k, ön-getirme + 16 GMS 86k, motor 68k (izlenen
  07.11 raporunda 98k, 86k, 81k). Shao'nun
  bu bloklar için ayrıntı vermemesi yüzünden farkın tam nedeni bilinmiyor `[Çıkarım]`.

## 2. Table II — başarım, güç, verim (Shao 200 MHz; bizim 40 MHz, place & route sonrası)

| | Shao | Bizim | Not |
|---|---|---|---|
| Frekans | 200 MHz | **40 MHz** (25 ns'te bütün kısıtlar tutuyor, WNS +0,173 ns) | `[Ölçüldü]` birleşik place & route, route tamam (0 hatalı net), satır bantlı pblock kat planı (D113). 5 ns'te route ediyor ama WNS −18,4 ns. Eski satır: sentez sonrası WNS −11,85 ns @ 5 ns → ~59 MHz tahmini |
| Tepe | — (yazılmamış) | 184,3 GOPS | 2304 MAC × 2 × 40 MHz (200 MHz'de 921,6) |
| Başarım | 771 GOPS | 10,9 GOPS (etkin, VGG16-like, batch 256) | `[Çıkarım]` D108'in çevrim modeli (RTL'e komut komut eşit `[Ölçüldü]`) × 40 MHz; 200 MHz'de 54,4 |
| Güç | 16,27 W | 4,68 W | `[Ölçüldü]` route sonrası vektörsüz `report_power` @ 40 MHz (güven "Medium", bağlamsız, I/O yok): dinamik 4,23 + statik 0,46. Eski satır: sentez sonrası @ 200 MHz 24,3 W |
| Verim | 47,38 GOPS/W | 2,32 GOPS/W (tepe ile 39,4) | etkin GOPS / güç |

- 40 MHz'in sınırlayan yolları (route sonrası, D113): ilk 20 yolun hepsi çipe yayılan kontrol netleri, 2 mantık seviyesi, gecikmenin
  ~%98–99'u tel: motorun FSM durumu → veri tamponu bank'larının BRAM enable'ı, `m_is_basla` → Psum BRAM'larının yazma izni. Aritmetik
  yollar (LMS, `P_grup` → `B_c8`, 42–49 seviye) hemen arkada (yerleşim sonrası 23,8 ns). Sentez sonrası en kötü yol CLU'daydı
  (`u_fe/a_r` → bölücü, 68 seviye; Shao CLU için "multi-stage pipelines" yazıyor, s. 5); place & route sonrası CLU sınırlayıcı değil.
  Frekansı yükseltmek RTL değişikliği ister (kontrol netlerinin kopyalanması, LMS/GMS pipeline'ı); yapılmadı, gelecek iş.
- Kaynak raporlar: `rtl/system_array/sentez_cikti/*_birlesik_kat25_route.txt` (zamanlama, güç, kaynak, route durumu), 5 ns koşusu
  `*_birlesik_kat_*`; sentez sonrası eski satırlar `zamanlama_{dizi,sistem}_sentez.txt`, `guc_{dizi,sistem}_sentez.txt`. Betik
  `rtl/system_array/yerlesim.tcl`.
- Güç: gerçek anahtarlama verisi olmadan (SAIF yok). Shao ölçüm mü tahmin mi yazmıyor. Shao'nun güç ve GOPS'u 200 MHz'de; bizimki
  40 MHz'de, frekansla kabaca doğru orantılı olduğu için aynı frekansta kıyas değil `[Çıkarım]`.

- Shao GOPS'un hesabını yazmıyor; 771, tepenin %83,7'si `[Çıkarım]`.
- Bizim etkin GOPS'un düşük olma nedeni (D108): çevrimlerin %80'i yükleme ve komut başı/sonu (komutlar sırayla,
  D50; yükleme akışla örtüşmüyor), akış sırasında MAC kullanımı %29,5 (derin katmanlarda 4×4 / 2×2 haritalar 16
  satırı doldurmuyor). Tavanlar (D108): yükleme yalnız hesapla örtüşseydi 68,0 GOPS @ 200 MHz / 13,6 @ 40 MHz
  (1,25×); yükleme işi tamamen kalksaydı 272,1 @ 200 MHz / 54,4 @ 40 MHz (5,0×). İkisi de iyimser tavan. (06.11–19.12 burada
  "tam örtüşseydi 272" yazıyordu; o sayı örtüşmenin değil, yükleme sıfırın tavanı.) Harici bellek modellenmedi (veri çip üstünde varsayıldı).

## 3. Fig. 9 — CIFAR-10 top-1 test hatası

**Güncel (29.11):** öğrenme etabından (22–26.11) sonra, düzeltilmiş kodla sıfırdan 200 epoch (`training/results/t200_sifirdan_mu5_k4`):

| | Shao (şekilden okunmuş, yaklaşık) | Bizim, 29.11 |
|---|---|---|
| VGG16-like int8 (teşhis ayarlarıyla), 30. epoch | ~%20 | %36,5 (test doğruluğu %63,48) `[Ölçüldü]` |
| VGG16-like int8 (teşhis ayarlarıyla), 200. epoch | ~%12 | **%26,1** (test doğruluğu %73,88; en iyi %74,6, 157. epoch) `[Ölçüldü]` |
| VGG16-like float32, 200. epoch (iskeletin tavanı) | — | %16,1 (test doğruluğu %83,9) `[Ölçüldü]` |

Bu int8 sonucu `hizli_model`'in teşhis bayraklarıyla alındı (görüntü başına G, a/e için round-to-nearest, m_u 5 → 4 → 3 ile
kesir 4); golden/RTL aritmetiği bu ayarları henüz içermiyor.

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
1. Place & route ancak satır bantlı pblock kat planıyla kapanıyor (D113); pblock'suz route level 7 ile düşüyor (D112). Table I sentez
   sonrası (LUT %77,1), route sonrası LUT 300.493 (%69,4).
2. 200 MHz tutmuyor: place & route sonrası 40 MHz (25 ns'te WNS +0,173 ns, D113). Sınırlayan yollar çipe yayılan kontrol netleri
   (FSM → BRAM enable, tel ~%99); sentez sonrası tahminde CLU → bölücü (68 seviye, ~59 MHz) en kötüydü. Frekans RTL değişikliğiyle
   (kontrol netlerinin kopyalanması, LMS/GMS pipeline'ı) yükselir; yapılmadı.
3. Pooling birimi yok (D39); ağın sonu s2 conv (D101). VGG16 (max-pool'lu) referansı yalnızca yazılımda (hizli_model'in maxpool/FC yolu).
4. Harici bellek / DDR yok; VGG ölçeği veri çip üstüne sığmaz (D103).
5. Komutlar sırayla, yükleme ile hesap örtüşmüyor (D50) → etkin GOPS düşük (D108).
6. Fig. 9'daki %73,9 golden/RTL'de olmayan üç ayarla (görüntü başına G, a/e round, kesir 4 bitli ağırlık) ve m_u 5 → 4 → 3 takvimiyle
   alındı; donanımın bit-exact modeliyle (m_u 2 → 1) %21,63. 16–17.12: Final Model'in aritmetiği (%84,99 ± 0,17, 2 seed) golden/RTL'e
   taşındı (D109); Fig. 9'un yeni karşılığı odur, Table I/II sentezi D109'la henüz tekrarlanmadı.
7. Açık sorular: WG'nin dizide açılımı (D73); CLU'nun son >>4'ü Shao'da çizilmemiş (D5).
8. RTL'in bit-exact doğruluğu test ağlarında (ag1–ag6; en çok 48 kanal, batch 4) gösterildi; VGG16-like ölçeği yalnız `hizli_model` ↔
   golden karşılaştırmasıyla sınandı; 10,9 GOPS (40 MHz; 200 MHz'de 54,4) çevrim modelinin tahmini (D103, D108, D113). Ayarlar ve run'lar: [`training/README.md`](training/README.md).

**Kapananlar:** gerçek bölücü IP'siyle sistem koşusu (Ego, 07.11, `dizi/run_sim.tcl`, altı test PASS; 29.11'de bütün RTL testleri,
39/39, gerçek IP'yle yeniden geçti).

## 5. Kaynak ayrımı: makale, bizim çıkarımımız, Claude
- **Ego'nun işi / bizzat doğrulanabilir:** PE ve SRU modülleri (Egemen'in testleri), Vivado'daki run_sim koşuları,
  makale okuması (Fig. 2, 3–6, 8, Table I/II).
- **Claude'dan gelen (sunmadan önce Ego'nun kontrol etmesi gereken):** D72–D108 kararlarının çoğu (dizi eşlemesi, tampon düzeni,
  donanımlaştırma, D101/D102 eğitim kararları), GOPS modeli (D108) ve "771 = tepenin %83,7'si" yorumu, Fig. 9
  farkının yorumu. Danışmana sunarken bunların hangisinin makaleden, hangisinin bizim çıkarımımız olduğu ayrıca belirtilmeli (`DEVIATIONS.md`'deki kanıt etiketleri).
