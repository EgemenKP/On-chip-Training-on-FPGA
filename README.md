# On-Chip-Training

Shao vd., *An FPGA-Based Reconfigurable Accelerator for Low-Bit DNN Training* (ISVLSI 2021) makalesindeki int8 on-chip
training hızlandırıcısının yeniden gerçeklenmesi: Verilog RTL, bit-exact Python golden modelleri ve donanımın yazılım
modeliyle CIFAR-10 üzerinde int8 training. NITI (TPDS 2022) yalnız Shao'nun sessiz kaldığı yerlerde hakem olarak
kullanılır. Bütün tasarım kararları ve makaleden sapmalar [`DEVIATIONS.md`](DEVIATIONS.md)'de (D1–D116).

## Durum özeti

**Donanım** ([`rtl/system_array/`](rtl/system_array/)): Shao Fig. 8'in 16×16 PE dizili tam sistemi. Bir training adımını
(FP + CLU + BP + WG + weight update) kendi FSM'iyle baştan sona çalıştırıyor; 7 test ağında (ag1–ag6, ag9) golden modelle bit-exact
(`tb_sistem_dizi` 66.457/66.457, 425.176 çevrim). VGG ölçeği parametreler (512 kanal, batch 256, 15 katman, D103).
Donanımlaştırma (Adım 5c, D94–D107): döngü sırası, register'lı komut sabitleri, sayaçlı adresler, satır başına line buffer,
BP s2 çıkışları PE FIFO'sunda, tek GMS takımı, bank tarafında yazma, gereksiz sıfırlama kapıları yok, MAC seçicisi DSP48E1'de,
pipeline aşaması.

**Sentez** (VC709, 200 MHz hedefi; 24.12, D115 dahil): LUT 218.489 (%50,4; Shao 171.248), BRAM 1.282 tile = 826 sistem + 456 Psum FIFO
(%87,2; Shao 896), DSP 2.323 (Shao 2.324).
**Place & route** (birleşik, tek çip, 25.12): satır bantlı pblock kat planıyla route tamam (0 hatalı net); 20 ns'te bütün zamanlama
kısıtları tutuyor → **50 MHz** (Shao 200; WNS +0,010 ns, D116). Güç 5,53 W @ 50 MHz (vektörsüz tahmin; Shao 16,27 @ 200). Etkin 13,6 GOPS, tepe 230,4
(D108'in çevrim modeli × 50 MHz; Shao 771 @ 200). Farkın dökümü: [`RESULTS.md`](RESULTS.md) §2.1; raporlar
[`rtl/system_array/sentez_cikti/`](rtl/system_array/sentez_cikti/).

**Training** ([`training/`](training/)): donanımın bugünkü aritmetiğiyle (Final Model, D109) sıfırdan 200 epoch int8 VGG16-like test
**%84,99 ± 0,17** (2 seed: 85,16 / 84,81; son 10 epoch ortalaması). Aynı ağın float training'i Xavier başlatmayla %83,96, He ile %88,07
(1'er seed; Shao ~%88, şekilden). Sayılar donanımın bit-exact yazılım modelinde ölçüldü, FPGA'da değil. Komut:
`egit.py --mod int --g_lms 7 --ae round --alt niti --mu 2`.

**Buraya nasıl gelindi:** D109 öncesi donanım aritmetiği aynı ağda 200 epoch'ta %21,63'te kaldı. 27.11'de golden/RTL'de olmayan üç teşhis
ayarıyla %73,9'a ulaşıldı. "Köprü deneyi" (04–09.12) Shao'dan en az sapan öğrenen yapılandırmayı buldu: SRU'nun 16'lık grupları ve batch
boyunca ortak G korunur; g LMS 7, a/e RTN, Alg. 1 satır 6 NITI alt yarısı. Bu üç ayar 16–17.12'de golden/RTL'e taşındı (D109). Ayrıntı:
[`docs/README.md`](docs/README.md), [köprü planı](docs/plans/2026-12-04-kopru-fark-tablosu.md), run dizini
[`training/results/README.md`](training/results/README.md).

## Repo haritası

| Klasör | İçerik |
|---|---|
| [`rtl/`](rtl/) | Verilog donanım: [`blocks/`](rtl/blocks/) (PE, SRU, CLU, function engine, CLU yuvarlama), [`system_step4/`](rtl/system_step4/) (Adım 4, tek PE'li sistem), [`system_array/`](rtl/system_array/) (güncel 16×16 sistem) |
| [`golden/`](golden/) | Python golden modeller ve RTL testlerinin okuduğu vektörler |
| [`training/`](training/) | CIFAR-10 int8 training (`egit.py`, `hizli_model.py`), teşhis betikleri, run sonuçları |
| [`docs/`](docs/) | Training deneylerinin planları ve ölçüm belgeleri (rehber: `docs/README.md`) |
| [`RESULTS.md`](RESULTS.md) | Shao'nun üç çıktısının (Table I, Table II, Fig. 9) karşılıkları |
| [`DEVIATIONS.md`](DEVIATIONS.md) | Tasarım kararlarının tek kaydı; sonunda eski yol → yeni yol eşlemesi |
| [`archive/`](archive/) | 03.11 öncesi `rtl/` ve `models/` kopyaları (yalnız karşılaştırma için) |

Her klasörün kendi README'si var: ne yapar, Shao'daki karşılığı, dosyalar, nasıl test edilir.

## Nereden başlamalı
1. Bu sayfa ve [`RESULTS.md`](RESULTS.md): ne yapıldı, ne çıktı.
2. [`rtl/README.md`](rtl/README.md): donanım blokları ve testleri.
3. [`docs/README.md`](docs/README.md): training deneylerinin zaman çizelgesi.
4. Bir karar için: [`DEVIATIONS.md`](DEVIATIONS.md) (önce dosyanın başındaki talimat bölümü).

## Testler

| Ne | Nasıl | Beklenen (29.11) |
|---|---|---|
| RTL | Vivado Tcl Console: `source <repo>/rtl/blocks/<blok>/run_sim.tcl` (5 blok) ve `rtl/system_step4/`, `rtl/system_array/` (7 betik) | hepsi PASS; sayılar [`rtl/README.md`](rtl/README.md)'de |
| Golden | üreticiler kendi klasöründe (ör. `golden/system_array`: `python dizi_sistem_golden.py`) | hata vermeden biter, `git status` vektörlerde değişiklik göstermez |
| Training modeli | `training/` içinde `python kontrol_hizli.py` (+ 4 `kontrol_*`) | `hizli_model` ↔ golden bit-exact, hepsi PASS |

Simülasyonda DSP için davranışsal model kullanılır (`SIM_DAVRANISSAL`, D105). 29.11'de RTL testlerinin hepsi (7 betik, 39 test) XSIM'de
davranışsal bölücüyle ve Ego'nun Vivado 2026.1 koşusunda gerçek `div_gen` IP'siyle geçti. D115 RTL'iyle (25.12) bölücüyü kullanan dört test
gerçek IP'yle, diğerleri davranışsal modelle geçti.

![Fig. 9 karşılığı: epoch'a göre test hatası; VGG16-like int8 (27.11, teşhis ayarlarıyla; Final Model değil) ve float32 (Xavier)](training/results/fig9.png)

## Sınırlamalar

Ayrıntı ve kaynaklar: [`RESULTS.md`](RESULTS.md) §4, [`DEVIATIONS.md`](DEVIATIONS.md).

1. **Route kat planına bağlı `[Ölçüldü]`:** her PE satırı kendi Psum belleği ve LMS'iyle bir yatay banda bağlanıyor (16 pblock, D113; `rtl/system_array/yerlesim.tcl`). D115'ten önce pblock'suz route düşüyordu (D112); D115 RTL'iyle pblock'suz denenmedi.
2. **200 MHz tutmuyor `[Ölçüldü]`:** place & route sonrası 50 MHz (20 ns, WNS +0,010 ns; pay çok ince, 48 MHz'de 0,79 ns, D116). En uzun yol CLU'dan bölücüye (69 seviye, 19,97 ns); hemen arkada çipe yayılan kontrol sinyalleri (19,74 ns, %96 tel). Yükseltmek RTL ister (CLU pipeline'ı, sinyal kopyalama); yapılmadı.
3. **VGG16-like bu çipte çalışmaz, harici bellek (DDR) yok:** ağırlıklar ağırlık tamponunun 12,5 katı; veri batch 256'da veri tamponunun 117,
   batch 1'de 7,5 katı `[Ölçüldü (hesap)]`. FSM'de tamponu adım ortasında yeniden dolduran bir komut da yok. VGG16-like sonuçları yazılım modelinden (D103).
4. **Max-pool ve FC donanımda yok:** ağın sonu s2 conv (D39, D101); max-pool/FC'li ağlar yalnız yazılımda.
5. **Training sonucu yazılım modelinden:** %84,99 bit-exact yazılım modelinde ölçüldü. Yapılandırma test doğruluğuna bakılarak seçildi, ayrı
   doğrulama kümesi yok. He başlatmalı float (%88,07) ~3 puan üstte.
6. **Komutlar sırayla:** yükleme hesapla örtüşmüyor, etkin GOPS tepenin %5,9'u (50 MHz'de 13,6 / 230,4; D50, D108).
7. **Açık sorular:** WG'nin dizide açılımı (D73), CLU'nun son >>4'ü (D5).
8. **Ölçek:** RTL'in bit-exact doğruluğu test ağlarında (ag1–ag6, ag9; en çok 48 kanal, batch 4) gösterildi; VGG16-like ölçeği yalnız
   `hizli_model` ↔ golden karşılaştırmasıyla sınandı, 13,6 GOPS (50 MHz) RTL'den çıkarılmış çevrim modelinin tahmini (D103, D108).
9. **Reset en az 3 çevrim sürmeli:** DİZİ komutunun başına denk gelen daha kısa bir reset'in hemen ardından `basla` verilirse sonuç yanlış
   çıkabilir (D116). Testler reset'i yalnız açılışta verir, o anda çalışan komut yok; test ve tez sonuçları etkilenmez. RTL
   düzeltilmedi.

## Geçmiş
- **03.11:** PE, SRU, CLU, ReLU, weight update, function engine, Master Controller (FSM) ve Adım 4 tam sistemi Vivado'da
  doğrulandı; FSM iki test ağının birer training adımını kendi komutlarıyla çalıştırıyor. Pooling kapsam dışı (D39). Aynı akşam
  bütün çalışma `final/` klasörüne kopyalandı: tek PE (D69; Shao Fig. 2'deki gibi 9 MAC ile 6 mod, eski sarmalayıcı 5 devre ve
  45 MAC'ti, sentezde LUT 5127 → 1445), tek SRU (D70; hedef girişi + 64 grup), düzeltmeler D68 ve D71. Beş `run_sim.tcl`
  Vivado'da gerçek bölücü IP'siyle PASS (04.11).
- **04.11, Adım 5a:** `pe_dizi.v`: 256 `pe_birlesik`; satır aynı girişi, sütun aynı ağırlığı paylaşıyor (Shao III-D, Fig. 8).
  Psum FIFO her PE'nin içinde (D74), MAC'ler DSP'de (D75). Açılım: FP/BP'de satırlara çıkış satırı (D72), WG'de giriş kanalı
  (D73, açık soru). `tb_pe_dizi` 2.363.392/2.363.392, 7 mutasyonun 7'si yakalandı. Sentez: DSP 2304, LUT 243.689.
- **04.11, Adım 5b:** Fig. 8'in bütün blokları RTL'de (D76–D93). Tam sistem bir training adımını kendi FSM'iyle koşturuyor;
  o gün 4 test ağıyla `tb_sistem_dizi` 4829/4829, ag1'de training adımı 2448 çevrim (Adım 4'te 25.434).
- **05–07.11, Adım 5c ve sentez:** donanımlaştırma (D94–D107), VGG ölçeği (D103), sentez/zamanlama/güç, GOPS modeli (D108).
- **05–26.11, CIFAR-10:** çerçeve NITI'nin kendi ağında doğrulandı (vggsmall7, 30 epoch test %76,5). VGG16-like (D101) 200 epoch
  önce %21,6'da kaldı; öğrenme etabı ve WG taşma düzeltmesiyle sıfırdan 200 epoch %73,9 (27.11). VGG16 referansı koşulmadı.
- **27–28.11:** training açığının teşhisi (karma arm'lar, seed tekrarı). Belgeler `docs/`.
- **29.11:** repo yeniden düzenlendi: `final/`'in içeriği köke çıktı (`rtl/`, `golden/`, `training/`), eski kopyalar `archive/`'a.
  Eski yolların karşılıkları `DEVIATIONS.md` sonundaki eşleme tablosunda.
