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

## Modül hiyerarşisi (güncel sistem)

`system_array/sistem_dizi.v`'nin örneklediği modüller (Verilog instantiation'larından); parantez içinde Shao Fig. 8'deki karşılığı:

```mermaid
flowchart TD
  S["sistem_dizi<br/>(Fig. 8, tam sistem)"]
  S --> FSM["master_controller_dizi<br/>(Master Controller)"]
  S --> VT["veri_tamponu<br/>(Input + Output Buffer, 16 bank)"]
  S --> AT["agirlik_tamponu<br/>(Weight Buffer, 16 bank)"]
  S --> M["dizi_motoru<br/>(DİZİ komutunun yürütücüsü)"]
  S --> FE["fe_top<br/>(Function Engine; sistemde CLU yolu)"]
  S --> WU["wu_unit × 9<br/>(weight update)"]
  M --> OG["on_getirme<br/>(Input/Weight Prefetch, line buffer)"]
  OG --> GMS["gms_group16 × 16<br/>(SRU: GMS)"]
  M --> PD["pe_dizi<br/>(16×16 PE)"]
  PD --> PE["pe_birlesik × 256<br/>(PE, Fig. 2)"]
  PE --> MAC["mac_dsp × 9<br/>(MAC, DSP48E1)"]
  PD --> PF["psum_bellek<br/>(256 Psum FIFO, BRAM)"]
  M --> LMS["lms_group16 × 16<br/>(SRU: LMS)"]
  M --> GM["global_max_reducer16<br/>(SRU: global maksimum → ortak G)"]
  FE --> CLU["clu_top<br/>(CLU, Fig. 7)"]
  CLU --> DIV["div_stage_ip → div_gen_0Z<br/>(Xilinx bölücü IP)"]
```

ReLU ve ReLU-geri `dizi_motoru`'nun yazma yolunda. `gms_group16` ve `lms_group16` içinde `sr_cekirdek` (Shao Alg. 1); FSM, motor ve ön-getirme içinde `katman_boyut`; `lms_group16` içinde ayrıca
`bit_length32`, `global_max_reducer16` içinde `max_tree`; `clu_top` içinde `epu`, `teu`, `max_tree`, `adder_tree`. Ayrıntı: [`system_array/DESIGN.md`](system_array/DESIGN.md).

## Testler nasıl çalıştırılır

Her klasördeki `run_sim.tcl`, Vivado Tcl Console'da çalıştırılır:

```
source C:/<repo yolu>/rtl/system_array/run_sim.tcl
```

Betik geçici bir Vivado projesi kurar, gerekli RTL'i ve `golden/` altındaki test vektörlerini ekler, her testbench'i XSIM'de
koşar ve sonda `SONUC ... PASS n/n` özetini yazar. Bölücü IP'si (`blocks/clu/ip/div_gen_0Z.xci`) bulunamazsa
`blocks/clu/sim_model/` altındaki davranışsal model kullanılır.

| Betik | Test sayısı | Beklenen |
|---|---|---|
| `blocks/pe/run_sim.tcl` | 7 testbench × 2 kaynak seti | hepsi HATALI=0 |
| `blocks/sru/run_sim.tcl` | 9 | hepsi PASS (ör. `tb_lms_uc` 20.013/20.013) |
| `blocks/clu/run_sim.tcl` | 1 | PASS |
| `blocks/clu_round/run_sim.tcl` | 1 | `tb_stok_yuvarla` 40.960/40.960 |
| `blocks/fe/run_sim.tcl` | 3 | `tb_fe_top` 456.144/456.144 |
| `system_step4/run_sim.tcl` | 6 | `tb_sistem` 21.415/21.415 |
| `system_array/run_sim.tcl` | 6 | `tb_sistem_dizi` 66.457/66.457 (425.176 çevrim) |

29.11'de 39 testin hepsi iki yolla geçti: XSIM'de davranışsal bölücüyle ve Ego'nun Vivado 2026.1 koşusunda gerçek `div_gen`
IP'siyle. Vivado uzun oturumda birkaç büyük testten sonra "Spawn failed" ya da `USF-XSim-62` verebilir; Vivado'yu yeniden açıp kalan
testleri `set sadece {tb_...}` ile koşmak yeter.

## Bağımlılıklar
`system_array` ve `system_step4`, `blocks/` altındaki modülleri doğrudan kullanır (kopya yok). Test vektörleri
[`golden/`](../golden/) altındadır; vektörleri üreten Python modelleri de oradadır.
