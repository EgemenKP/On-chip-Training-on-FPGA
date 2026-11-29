# rtl/blocks/clu/: Cross-Entropy Loss Unit (CLU)

> **Durum:** ✅ Güncel; `fe/fe_top.v` ve iki sistem bu bloğu kullanır.
> **Ne:** Ağın çıkışından (10 sınıf) softmax + cross-entropy türevini int8 olarak hesaplar; backward pass'in ilk hatası.
> Exponential, Taylor açılımı, max tree, adder tree ve bölücüden oluşur.
> **Shao'daki karşılığı:** Algoritma 2 (s. 256), Fig. 7.
> **İlgili kararlar:** D1–D5 (CLU bölümü; D4: log2(e) ≈ 184/2^7, D5: son >>4), D57/D60 (>>4'ün yuvarlaması), D62 (hazır sinyali).

## Dosyalar

| Dosya | Görevi |
|---|---|
| `clu_top.v` | CLU, Fig. 7'nin yapısal gerçeklemesi |
| `max_tree.v` | Fig. 7 "Max Tree" |
| `adder_tree.v` | Fig. 7 "Adder Tree" (iki kez kullanılıyor) |
| `epu.v` | Exponential Unit (Fig. 7, sağ alt) |
| `teu.v` | Taylor Expansion Unit (Fig. 7, gri kutu) |
| `div_stage_ip.v` | Fig. 7'deki bölücü; gerçek Xilinx Divider IP'si |
| `ip/div_gen_0Z.xci` | Bölücü IP tanımı (Vivado üretir) |
| `sim_model/div_gen_0Z_davranissal.v` | IP üretilemediğinde simülasyon için davranışsal bölücü |
| `tb_clu.sv` | Testbench |

## Nasıl test edilir
Vivado Tcl Console: `source C:/<repo yolu>/rtl/blocks/clu/run_sim.tcl`. Vektörler: [`golden/blocks/clu/vectors/vectors.txt`](../../../golden/blocks/clu/vectors/).
Beklenen: `tb_clu` "TUM TESTLER GECTI". Betik önce gerçek bölücü IP'sini üretmeyi dener; olmazsa davranışsal modeli kullanır
ve özetin başında hangisinin kullanıldığını yazar.
29.11: Ego'nun Vivado 2026.1 koşusunda gerçek `div_gen` IP'siyle de bu sayılarla geçti.

## Bağımlılıklar
Golden model: [`golden/blocks/clu/`](../../../golden/blocks/clu/).
