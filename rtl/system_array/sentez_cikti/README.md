# rtl/system_array/sentez_cikti/: son sentezin raporları

> **Durum:** ✅ `RESULTS.md` Table I ve Table II'deki sentez sayılarının kaynağı.
> **Ne:** `sentez.tcl`'in son çalıştırmasının Vivado 2026.1 raporları (parça xc7vx690tffg1761-2, VC709; saat 5,000 ns = 200 MHz).
> **Tarih:** **iki parçanın kaynak ve zamanlama raporları 17.12.2026, D109, D110 (GMS daraltma), D111 (Psum FIFO → BRAM) ve D112
> (A_grup seçimi pe_dizi'de) dahil** (`set hizli 0`, `set duzlestir none`, `set guc 0`). Güç raporları 07.11.2026 (D109 öncesi, yeniden koşulmadı).
> Önceki raporlar ve checkpoint'ler git dışında `d112once_` (D111 sonrası), `d110once_` (D109 sonrası) ve `d108son_` (D109 öncesi sistem) önekleriyle duruyor.
> 29.11'deki klasör taşımasından beri `sentez.tcl` yeniden çalıştırılmadı: rapor başlıklarındaki dosya yolları o günün yoludur
> (`<repo>/final/rtl/dizi/...` = bugünkü `rtl/system_array/...`). Rapor başlıklarındaki bilgisayar adı `<host>`, yerel klasör
> `<repo>` olarak gizlendi; sayılar değiştirilmedi.

## Sentez neden iki parça

Tam sistemin tek seferde sentezi 15 GB RAM'li bilgisayarda bellek sınırına dayandı (04.11). Bu yüzden:
- **dizi:** `pe_dizi` (256 PE + Psum FIFO'ları, `psum_bellek`, D111) tek başına.
- **sistem:** `sistem_dizi`, `pe_dizi` kara kutu olarak (`pe_dizi_kara_kutu.v`): FSM, ön-getirme, dizi motoru, tamponlar, CLU +
  bölücü IP, weight update.

Tam sistemin kaynağı = iki parçanın toplamı. Sentez bağlamsız (out-of-context): üst modülün portları pinlere atanmaz.
Sayılar sentez sonrasıdır. Birleşik place & route: pblock'suz route level 7 ile düştü (17.12, D112); satır bantlı pblock kat
planıyla route tamam, 25 ns'te zamanlama tutuyor (18.12, D113, `../yerlesim.tcl`).

## Dosyalar ve RESULTS karşılıkları

| Dosya | İçerik | RESULTS'taki yeri |
|---|---|---|
| `kaynak_dizi_sentez.txt`, `kaynak_sistem_sentez.txt` | `report_utilization` | Table I: LUT 147.315 + 186.606 = 333.921 (D112 öncesi 98.465 + 243.920 = 342.385; D110/D111 öncesi 148.214 + 297.479), LUTRAM 0 + 1.142, FF 35.025 + 28.135, BRAM tile 456 + 824 (dizide 448 RAMB36 + 16 RAMB18, sistemde 816 RAMB36 + 16 RAMB18), DSP 2.304 + 50 |
| `kaynak_hiyerarsi_dizi_sentez.txt`, `kaynak_hiyerarsi_sistem_sentez.txt` | `report_utilization -hierarchical -hierarchical_depth 3` | Blok başına LUT. Sistem raporu (17.12, D110 sonrası): ön-getirme + 16 GMS 34.615 (GMS grubu 1.126); D110 öncesi (17.12, D109): motorun kendi mantığı 81.045, 16 LMS 16 × 6.600 = 105.600, ön-getirme + 16 GMS 87.861 (07.11'de 80.750, 16 × 6.146 = 98.336, 86.069). RESULTS Table I notundaki 97k / 86k / 68k 06.11'deki hızlı sentezden (D106) |
| `zamanlama_dizi_sentez.txt`, `zamanlama_sistem_sentez.txt` | `report_timing_summary -max_paths 10` | Table II: WNS −11,849 ns (sistem; en kötü yol CLU → bölücü), `pe_dizi` tek başına WNS +0,954 ns (D111 öncesi +1,000) |
| `guc_dizi_sentez.txt`, `guc_sistem_sentez.txt` | `report_power` (vektörsüz, güven "Medium") | Table II: dinamik 9,033 + 14,637 W, statik 0,618 W (bir kez sayılır) |
| `kaynak_birlesik_kat25_route.txt`, `zamanlama_birlesik_kat25_route.txt`, `route_durum_birlesik_kat25.txt`, `guc_birlesik_kat25_route.txt` | birleşik place & route, pblock + 25 ns, route sonrası (18.12, D113) | Table II: 40 MHz (WNS +0,173 ns), güç 4,683 W; route 573.559 / 573.559 net; LUT 300.493 |
| `zamanlama_birlesik_kat_route.txt`, `route_durum_birlesik_kat.txt` | aynı, pblock + 5 ns (18.12) | D113: 5 ns'te de route tamam, WNS −18,442 ns |
| `saat.xdc` | 5 ns saat kısıtı (sentez) | — |
| `pe_dizi_kara_kutu.v` | sistem parçasında `pe_dizi`'nin kara kutu tanımı (`sentez.tcl` üretir) | — |

`.dcp` checkpoint'leri, `.log` dosyaları ve ara aşamaların raporları (`3f_`, `ab_`, `cd_`, `f3once_`, `f4d106_` önekli; D94–D107
ölçümleri) git dışıdır.

## Yeniden üretmek

Vivado Tcl Console: `set asama dizi ; source <repo>/rtl/system_array/sentez.tcl`, sonra `set asama sistem ; source ...` (ayrıntı
`sentez.tcl`'in başında). "sistem" parçası varsayılan olarak hızlı sentezle koşar (`-directive RuntimeOptimized
-no_timing_driven`); RESULTS'taki 297.479 LUT (D109 öncesi 288.126), zamanlamaya duyarlı sentezdir (`set hizli 0`, `set duzlestir none`; `sentez.tcl`'in varsayılanı `rebuilt`; DEVIATIONS D107 "07.11 sentezi"). Yeniden koşmak bu dosyaların üzerine
yazar ve başlıklara gerçek bilgisayar adını ve yolu geri koyar.
