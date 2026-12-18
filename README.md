# On-Chip-Training

Shao vd., *An FPGA-Based Reconfigurable Accelerator for Low-Bit DNN Training* (ISVLSI 2021) makalesindeki int8 on-chip
training hızlandırıcısının yeniden gerçeklenmesi: Verilog RTL, bit-exact Python golden modelleri ve donanımın yazılım
modeliyle CIFAR-10 üzerinde int8 training. NITI (TPDS 2022) yalnız Shao'nun sessiz kaldığı yerlerde hakem olarak
kullanılır. Bütün tasarım kararları ve makaleden sapmalar [`DEVIATIONS.md`](DEVIATIONS.md)'de (D1–D113).

## Durum özeti

**Donanım** ([`rtl/system_array/`](rtl/system_array/)): Shao Fig. 8'in 16×16 PE dizili tam sistemi. Bir training adımını
(FP + CLU + BP + WG + weight update) kendi FSM'iyle baştan sona çalıştırıyor; 6 test ağında (ag1–ag6) golden modelle bit-exact
(`tb_sistem_dizi` 65.142/65.142, 419.000 çevrim). VGG ölçeği parametreler (512 kanal, batch 256, 15 katman, D103).
Donanımlaştırma (Adım 5c, D94–D107): döngü sırası, register'lı komut sabitleri, sayaçlı adresler, satır başına line buffer,
BP s2 çıkışları PE FIFO'sunda, tek GMS takımı, bank tarafında yazma, gereksiz sıfırlama kapıları yok, MAC seçicisi DSP48E1'de,
pipeline aşaması.

**Sentez** (VC709, 200 MHz hedefi; iki parça 17.12, D109–D112 dahil): LUT 333.921 (%77,1; D112 öncesi 342.385, D110/D111 öncesi 445.693, %102,9; Shao 171.248), BRAM 1.280 tile = 824 tampon + 456 Psum FIFO (%87,1; Shao 896),
DSP 2.354 (Shao 2.324).
**Place & route** (birleşik, tek çip, 18.12, D113): satır bantlı pblock kat planıyla route tamam (0 hatalı net); 25 ns'te bütün
zamanlama kısıtları tutuyor → **40 MHz** (Shao 200). Güç 4,68 W @ 40 MHz (vektörsüz tahmin; Shao 16,27 @ 200). Etkin 10,9 GOPS,
tepe 184,3 (D108'in çevrim modeli × 40 MHz; Shao 771 @ 200). Ayrıntı: [`RESULTS.md`](RESULTS.md); raporlar [`rtl/system_array/sentez_cikti/`](rtl/system_array/sentez_cikti/).

**Training** ([`training/`](training/)): sıfırdan 200 epoch int8 VGG16-like test **%73,9**; aynı ağın float training'i %83,9
(Shao ~%88). **Bu sonuç donanımın birebir modeliyle değil, yazılım modelindeki üç teşhis ayarıyla alındı:** SRU'nun ortak üssünü
görüntü başına almak, a/e için round-to-nearest, ağırlığı 4 kesir bitiyle tutmak (22–26.11 "öğrenme etabı"; ayrıca bir taşma hatası
düzeltildi). Bu ayarlar golden/RTL'e taşınmadı. Donanımın bit-exact modeliyle aynı ağ 200 epoch'ta test %21,63'te kaldı; iki run m_u takviminde
de ayrılıyor (ana sonuç 5 → 4 → 3, bit-exact run 2 → 1), yani fark yalnız üç ayara bağlanamaz. Ayarların
listesi: [`training/README.md`](training/README.md). Kalan 10 puanlık açığın teşhisi (27–28.11): kayıp forward pass'te
değil, training yolunda; tek seed'le en güçlü sinyal SRU'nun ortak G'si, ama seed variance ~2,3 puan. Deneylerin hikâyesi:
[`docs/README.md`](docs/README.md).

**03–09.12 güncellemesi:** ana sonuç ikinci seed'le T (ep191–200 ort.) 74,29 ± 0,22. "Köprü deneyi"nde NITI'nin aritmetik ayarları
aynı ağda float'a yetişti (T 84,31 ± 0,14, 2 seed). Shao'dan en az sapan öğrenen yapılandırma (C2d, "Final Model": SRU 16'lık
gruplar ve batch boyunca ortak G korunur; g LMS 7, a/e RTN, Alg. 1 satır 6 NITI alt yarısı) iki seed'de T **%84,99 ± 0,17**
(85,16 / 84,81) [Kesin]. **16–17.12:** bu üç ayar golden/RTL'e taşındı (D109, `d109-final-model` dalı); 16×16 sistemin
bit-exact modeli artık Final Model (`egit.py ... --g_lms 7 --ae round --alt niti`). Sentezi henüz yapılmadı. Ayrıntı: [köprü planı](docs/plans/2026-12-04-kopru-fark-tablosu.md),
run dizini [`training/results/README.md`](training/results/README.md).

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
| Golden | `golden/blocks/pe`: `python kontrol_pe.py`; `golden/blocks/sru`: `python kontrol_sru.py` | hata vermeden biter; çıktıdaki karşılaştırmalar `True` / fark 0 (PASS satırı basmaz) |
| Training modeli | `training/` içinde `python kontrol_hizli.py` (+ 4 `kontrol_*`) | `hizli_model` ↔ golden bit-exact, hepsi PASS |

Simülasyonda DSP için davranışsal model kullanılır (`SIM_DAVRANISSAL`, D105). 29.11'de RTL testlerinin hepsi (7 betik, 39 test) XSIM'de
davranışsal bölücüyle ve Ego'nun Vivado 2026.1 koşusunda gerçek `div_gen` IP'siyle geçti.

![Fig. 9 karşılığı: epoch'a göre test hatası; VGG16-like int8 (teşhis ayarlarıyla) ve float32](training/results/fig9.png)

## Sınırlamalar

Ayrıntı ve kaynaklar: [`RESULTS.md`](RESULTS.md) §4, [`DEVIATIONS.md`](DEVIATIONS.md).

1. **Route yalnız kat planıyla kapanıyor `[Ölçüldü]`:** pblock'suz birleşik place & route üç koşuda level 7 ile düştü (17.12, D112). Teşhis: PE dizisi ve LMS çipe dağınık yerleşiyordu (motor ↔ pe_dizi dikey tel talebinin ~%25'i, on_getirme ~%5). PE satırı + Psum + P_grup + LMS'i yatay bantlara bağlayan 16 pblock ile route tamam, RTL değişmedi (18.12, D113; `rtl/system_array/yerlesim.tcl`).
2. **200 MHz tutmuyor `[Ölçüldü]`:** place & route sonrası 40 MHz (25 ns, WNS +0,173 ns). Sınırlayan yollar çipe yayılan kontrol netleri (FSM → veri tamponu BRAM enable, tel ~%99); hemen arkada 0 FF'li LMS ağacı (42–49 seviye). Yükseltmek RTL ister (kopyalama, LMS/GMS pipeline'ı); yapılmadı (D113).
3. **Harici bellek (DDR) yok:** VGG ölçeğinde veri ve ağırlıklar çip üstü tampona sığmaz (D103).
4. **Max-pool ve FC donanımda yok:** ağın sonu s2 conv (D39, D101); max-pool/FC'li ağlar yalnız yazılımda.
5. **Training sonucu yazılım ayarlarına bağlı:** %73,9 golden/RTL'de olmayan üç ayarla ve m_u 5 → 4 → 3 takvimiyle; donanımın D109
   öncesi modeliyle (m_u 2 → 1) %21,63. D109'dan sonra donanımın modeli Final Model'dir (%84,99 ± 0,17, 2 seed).
6. **Komutlar sırayla:** yükleme hesapla örtüşmüyor, etkin GOPS tepenin %5,9'u (40 MHz'de 10,9 / 184,3; D50, D108, D113).
7. **Açık sorular:** WG'nin dizide açılımı (D73), CLU'nun son >>4'ü (D5).
8. **Ölçek:** RTL'in bit-exact doğruluğu test ağlarında (ag1–ag6; en çok 48 kanal, batch 4) gösterildi; VGG16-like ölçeği yalnız
   `hizli_model` ↔ golden karşılaştırmasıyla sınandı, 10,9 GOPS (40 MHz) RTL'den çıkarılmış çevrim modelinin tahmini (D103, D108, D113).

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
