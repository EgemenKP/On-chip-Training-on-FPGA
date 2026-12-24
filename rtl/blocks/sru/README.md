# rtl/blocks/sru/: Scaling and Rounding Unit (SRU)

> **Durum:** ✅ Güncel; iki sistem de bu klasördeki bütün `.v` dosyalarını kullanır.
> **Ne:** PE'lerin int32 sonuçlarını int8'e indirir. İki aşamalı: **LMS** (local maximum scaling) her 16 değerlik grubu
> kendi en büyük değerine göre ölçekler; **GMS** (global maximum scaling) grupları ortak bir üsse (G) hizalar. Yuvarlama
> Shao'nun Algoritma 1'i (pseudo-stochastic).
> **Shao'daki karşılığı:** II-B-1 (s. 255), Algoritma 1 (s. 256), III-B ve Fig. 6 (s. 257), Fig. 8 (s. 258).
> **İlgili kararlar:** D30, D33, D37, D59 (doyma yok), D61 (hedef girişi), D63 (64 grup), D70 (tek SRU), D71, D76.

## Dosyalar

| Dosya | Görevi |
|---|---|
| `sru_top.v` | Tek SRU kanalı, Fig. 6'nın iki fazlı akışı |
| `sru_channel.v` | `sru_top`'un 16 paralel entegrasyona uygun hâli |
| `sru_array.v` | 16 PE satırının her birine bir SRU (Fig. 8) |
| `lms_group16.v`, `gms_group16.v` | LMS ve GMS, en fazla 16 elemanlık grup |
| `global_max_b.v`, `global_max_reducer16.v` | Fig. 6'daki Max Regs ve global maksimum mantığı |
| `bit_length32.v` | B(V): bir sayıyı temsil etmek için gereken en az bit |
| `sr_cekirdek.v` | Yuvarlayıcı: Shao Algoritma 1 (s. 256) ve D109 seçenekleri; LMS ve GMS bunu paylaşır |
| `stochastic_round.v` | `sr_cekirdek`'in işaretli girişli hâli (GMS) |
| `tb_*.sv` | Testbench'ler |

## Nasıl test edilir
Vivado Tcl Console: `source C:/<repo yolu>/rtl/blocks/sru/run_sim.tcl`. Vektörler: [`golden/blocks/sru/vectors/`](../../../golden/blocks/sru/vectors/)
ve `golden/blocks/fe/vectors/wu_katman.txt`. Beklenen: 9 testbench PASS (`tb_bm_official` 154/154, `tb_sround_official`
2.297/2.297, `tb_lms_uc` 20.013/20.013, `tb_sru_gradyan` 1.865/1.865, `tb_sr_referans` 1.016.384/1.016.384; diğerleri "TUM TESTLER GECTI").
29.11: Ego'nun Vivado 2026.1 koşusunda da bu sayılarla geçti.

## Bağımlılıklar
`tb_sru_gradyan` için `blocks/clu/max_tree.v` ve `blocks/fe/wu_unit.v`. Golden model: [`golden/blocks/sru/`](../../../golden/blocks/sru/).
