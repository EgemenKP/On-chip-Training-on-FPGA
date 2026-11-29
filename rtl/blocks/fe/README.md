# rtl/blocks/fe/: Function engine (ReLU, weight update, CLU)

> **Durum:** ✅ Güncel; iki sistem bu klasördeki üç modülü kullanır.
> **Ne:** PE dizisi dışında kalan işlemler: ReLU, ağırlık güncellemesi (W − g, ±127 sınırı) ve CLU'yu tek üst modülde birleştirir.
> **Shao'daki karşılığı:** Fig. 8 (function engine; ReLU, weight update ve CLU birimleri), s. 258.
> **İlgili kararlar:** D41 (w − g taşması), D62 (`fe_top`, CLU hazır sinyali).

## Dosyalar

| Dosya | Görevi |
|---|---|
| `relu_unit.v` | ReLU birimi, N paralel şerit |
| `wu_unit.v` | Weight update birimi, N paralel şerit |
| `fe_top.v` | Function engine üst modülü: ReLU + WU + CLU |
| `tb_relu.sv`, `tb_wu.sv`, `tb_fe_top.sv` | Testbench'ler |

## Nasıl test edilir
Vivado Tcl Console: `source C:/<repo yolu>/rtl/blocks/fe/run_sim.tcl`. Vektörler: [`golden/blocks/fe/vectors/`](../../../golden/blocks/fe/vectors/).
Beklenen: `tb_relu` 196.608/196.608, `tb_wu` 65.536/65.536, `tb_fe_top` 456.144/456.144.
29.11: Ego'nun Vivado 2026.1 koşusunda gerçek `div_gen` IP'siyle de bu sayılarla geçti.

## Bağımlılıklar
`blocks/sru/` (bütün `.v`) ve `blocks/clu/`; bölücü IP'si `blocks/clu/ip/`. Golden model: [`golden/blocks/fe/`](../../../golden/blocks/fe/).
