# rtl/: donanım (Verilog)

> **Durum:** ✅ Güncel. Shao (ISVLSI 2021) int8 on-chip training hızlandırıcısının RTL'i.
> **Ne:** Yapı taşı blokları (`blocks/`) ve bunları birleştiren iki tam sistem: ara adım olan tek PE'li sistem
> (`system_step4/`) ve güncel 16×16 PE dizili sistem (`system_array/`).
> **Shao'daki karşılığı:** Bölüm III, Fig. 2–8. **Kararlar:** `DEVIATIONS.md`.

## Klasörler

| Klasör | Ne | Shao | Durum |
|---|---|---|---|
| [`blocks/pe/`](blocks/pe/) | Processing Element: 9 MAC, 6 mod (FP/BP/WG × stride 1/2) | III-A, Fig. 2–5 | ✅ |
| [`blocks/sru/`](blocks/sru/) | Scaling and Rounding Unit: int32 → int8 (LMS + GMS) | II-B-1, Alg. 1, III-B, Fig. 6 | ✅ |
| [`blocks/clu/`](blocks/clu/) | Cross-Entropy Loss Unit: çıkış hatası | Alg. 2, Fig. 7 | ✅ |
| [`blocks/fe/`](blocks/fe/) | Function engine: ReLU, weight update, CLU'yu birleştiren üst modül | Fig. 8 | ✅ |
| [`blocks/clu_round/`](blocks/clu_round/) | CLU çıkışı için stokastik yuvarlama birimi | — (D57) | 💤 hazır, kullanılmıyor (D60) |
| [`system_step4/`](system_step4/) | Adım 4: tek PE'li tam sistem (FSM + veri yolu) | Fig. 8 (denetleyici) | ⚠️ eski mimari, testleri geçiyor |
| [`system_array/`](system_array/) | Adım 5: 16×16 PE dizili tam sistem, sentez betiği | III-D, Fig. 8 | ✅ güncel sistem |

Durum işaretleri: ✅ güncel · ⚠️ eski mimari ama testli · 💤 hazır ama sistemde kullanılmıyor · 🗄️ arşiv.

`project_2.gen/` (git dışı) Vivado'nun ürettiği bölücü IP çıktısıdır.

## Testler nasıl çalıştırılır

Her klasördeki `run_sim.tcl`, Vivado Tcl Console'da çalıştırılır:

```
source C:/<repo yolu>/rtl/system_array/run_sim.tcl
```

Betik geçici bir Vivado projesi kurar, gerekli RTL'i ve `golden/` altındaki test vektörlerini ekler, her testbench'i XSIM'de
koşar ve sonda `SONUC ... PASS n/n` özetini yazar. Bölücü IP'si (`blocks/clu/ip/div_gen_0Z.xci`) bulunamazsa
`blocks/clu/sim_model/` altındaki davranışsal model kullanılır.

| Betik | Test sayısı | Beklenen (29.11, davranışsal bölücüyle XSIM) |
|---|---|---|
| `blocks/pe/run_sim.tcl` | 7 testbench × 2 kaynak seti | hepsi HATALI=0 |
| `blocks/sru/run_sim.tcl` | 8 | hepsi PASS (ör. `tb_lms_uc` 20.013/20.013) |
| `blocks/clu/run_sim.tcl` | 1 | PASS |
| `blocks/clu_round/run_sim.tcl` | 1 | `tb_stok_yuvarla` 40.960/40.960 |
| `blocks/fe/run_sim.tcl` | 3 | `tb_fe_top` 456.144/456.144 |
| `system_step4/run_sim.tcl` | 6 | `tb_sistem` 21.415/21.415 |
| `system_array/run_sim.tcl` | 6 | `tb_sistem_dizi` 65.142/65.142 (419.000 çevrim) |

## Bağımlılıklar
`system_array` ve `system_step4`, `blocks/` altındaki modülleri doğrudan kullanır (kopya yok). Test vektörleri
[`golden/`](../golden/) altındadır; vektörleri üreten Python modelleri de oradadır.
