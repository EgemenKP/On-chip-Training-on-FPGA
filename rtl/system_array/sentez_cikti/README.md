# rtl/system_array/sentez_cikti/: son sentezin raporları

> **Durum:** ✅ `RESULTS.md` Table I ve Table II'deki sentez sayılarının kaynağı.
> **Ne:** `sentez.tcl`'in son çalıştırmasının Vivado 2026.1 raporları (parça xc7vx690tffg1761-2, VC709; saat 5,000 ns = 200 MHz).
> **Tarih:** iki parçanın kaynak ve zamanlama raporları 24.12.2026, birleşik place & route (`kat20`) 25.12.2026 (D116); ikisi de D115 RTL'iyle
> (`set hizli 0`, `set duzlestir none`, `set guc 0`). **Eski RTL'e ait olanlar:** `kat25` ve `kat` raporları 18.12 (D113), `guc_dizi_sentez` ve
> `guc_sistem_sentez` 07.11 (D109 öncesi). Rapor başlıklarındaki bilgisayar adı `<host>`, yerel klasör `<repo>` olarak gizlendi; sayılar
> değiştirilmedi.

## Sentez neden iki parça

Tam sistemin tek seferde sentezi 15 GB RAM'li bilgisayarda bellek sınırına dayandı (04.11). Bu yüzden:
- **dizi:** `pe_dizi` (256 PE + Psum FIFO'ları, `psum_bellek`, D111) tek başına.
- **sistem:** `sistem_dizi`, `pe_dizi` kara kutu olarak (`pe_dizi_kara_kutu.v`): FSM, ön-getirme, dizi motoru, tamponlar, CLU +
  bölücü IP, weight update.

Tam sistemin kaynağı = iki parçanın toplamı. Sentez bağlamsız (out-of-context): üst modülün portları pinlere atanmaz.
Sayılar sentez sonrasıdır. Birleşik place & route satır bantlı pblock kat planıyla yapılır (D113, `../yerlesim.tcl`); 20 ns'te zamanlama
tutuyor (25.12, D116). `kat20` raporları saat ağını içerir; `kat25` ve `kat` saat ağını gecikmesiz sayan eski betiğin çıktısı.

## Dosyalar ve RESULTS karşılıkları

| Dosya | İçerik | RESULTS'taki yeri |
|---|---|---|
| `kaynak_dizi_sentez.txt`, `kaynak_sistem_sentez.txt` | `report_utilization` | Table I: LUT 92.344 + 126.145 = 218.489, LUTRAM 0 + 1.054, FF 35.005 + 27.885, BRAM tile 456 + 826 (dizide 448 RAMB36 + 16 RAMB18, sistemde 818 + 16), DSP 2.304 + 19 |
| `kaynak_hiyerarsi_dizi_sentez.txt`, `kaynak_hiyerarsi_sistem_sentez.txt` | `report_utilization -hierarchical -hierarchical_depth 3` | Blok başına LUT: PE 271, LMS 3.810, GMS 1.222, `pe_dizi` çıkış seçimi 22.547, ön-getirme 13.716 |
| `zamanlama_dizi_sentez.txt`, `zamanlama_sistem_sentez.txt` | `report_timing_summary -max_paths 10` | 5 ns hedefinde WNS −11,856 ns (sistem; CLU → bölücü), +1,078 ns (`pe_dizi` tek başına) |
| `kaynak_birlesik_kat20_route.txt`, `zamanlama_birlesik_kat20_route.txt`, `route_durum_birlesik_kat20.txt`, `guc_birlesik_kat20_route.txt` | birleşik place & route, pblock + 20 ns, route + phys_opt sonrası (25.12, D116) | Table II: 50 MHz (WNS +0,010 ns), 5,533 W; 420.184 / 420.184 net; LUT 202.529 |
| `guc_dizi_sentez.txt`, `guc_sistem_sentez.txt` | `report_power` (vektörsüz), 07.11 | Eski RTL; RESULTS artık kullanmıyor |
| `kaynak_birlesik_kat25_route.txt`, `zamanlama_birlesik_kat25_route.txt`, `route_durum_birlesik_kat25.txt`, `guc_birlesik_kat25_route.txt` | birleşik place & route, pblock + 25 ns, route sonrası (18.12, eski RTL) | D113: 40 MHz (WNS +0,173 ns), güç 4,683 W; route 573.559 / 573.559 net; LUT 300.493 |
| `zamanlama_birlesik_kat_route.txt`, `route_durum_birlesik_kat.txt` | aynı, pblock + 5 ns (18.12, eski RTL) | D113: 5 ns'te de route tamam, WNS −18,442 ns |
| `saat.xdc` | 5 ns saat kısıtı (sentez) | — |
| `pe_dizi_kara_kutu.v` | sistem parçasında `pe_dizi`'nin kara kutu tanımı (`sentez.tcl` üretir) | — |

`.dcp` checkpoint'leri, `.log` dosyaları ve ara aşamaların raporları (`3f_`, `ab_`, `cd_`, `f3once_`, `f4d106_` önekli; D94–D107
ölçümleri) git dışıdır.

## Yeniden üretmek

Vivado Tcl Console: `set asama dizi ; source <repo>/rtl/system_array/sentez.tcl`, sonra `set asama sistem ; source ...` (ayrıntı
`sentez.tcl`'in başında). "sistem" parçası varsayılan olarak hızlı sentezle koşar (`-directive RuntimeOptimized
-no_timing_driven`); RESULTS'taki sayılar zamanlamaya duyarlı sentezdir (`set hizli 0`, `set duzlestir none`). Place & route:
`yerlesim.tcl -tclargs kuru`, sonra `yerlesim.tcl -tclargs kat 20`. Yeniden koşmak bu dosyaların üzerine
yazar ve başlıklara gerçek bilgisayar adını ve yolu geri koyar.
