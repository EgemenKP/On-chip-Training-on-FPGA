# rtl/blocks/clu_round/: CLU çıkışı için stokastik yuvarlama

> **Durum:** 💤 Hazır ve testli, ama sistemde kullanılmıyor (D60: şimdilik en yakına yuvarlama).
> **Ne:** CLU'nun son `>>4` kaydırmasını LFSR tabanlı stokastik yuvarlamayla yapan birim; 10 kanal, her kanal kendi tohumuyla.
> **Shao'daki karşılığı:** Shao bu son kaydırmayı çizmiyor (D5); birim bizim seçeneğimiz (D57).
> **İlgili kararlar:** D5, D8, D57, D60.

## Dosyalar

| Dosya | Görevi |
|---|---|
| `stok_yuvarla.v` | Bir kanal, `>>4` stokastik yuvarlama |
| `tb_stok_yuvarla.sv` | 10 kanal testbench |

## Nasıl test edilir
Vivado Tcl Console: `source C:/<repo yolu>/rtl/blocks/clu_round/run_sim.tcl`. Vektörler:
[`golden/blocks/clu_round/vectors/`](../../../golden/blocks/clu_round/vectors/). Beklenen: `tb_stok_yuvarla` 40.960/40.960.
29.11: Ego'nun Vivado 2026.1 koşusunda da bu sayılarla geçti.

## Bağımlılıklar
Golden model: [`golden/blocks/clu_round/`](../../../golden/blocks/clu_round/).
